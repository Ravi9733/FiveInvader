#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT"

fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

command -v cmake >/dev/null || fail "CMake is required."
command -v ninja >/dev/null || fail "Ninja is required."
command -v python3 >/dev/null || fail "Python 3 is required."
command -v git >/dev/null || fail "Git is required to fetch repository dependencies."
command -v gradle >/dev/null || fail "Gradle is required to package the Android APK."

# CMakePresets.json uses schema version 8, which requires CMake 3.27+.
CMAKE_VERSION="$(cmake --version | awk 'NR == 1 { print $3 }')"
python3 - "$CMAKE_VERSION" <<'PY'
import sys

version = tuple(int(part) for part in sys.argv[1].split(".")[:3])
if version < (3, 27, 0):
    raise SystemExit(
        f"CMake 3.27 or newer is required by CMakePresets.json version 8; found {sys.argv[1]}."
    )
PY

ANDROID_NDK_HOME="$(printenv ANDROID_NDK_HOME || true)"
if [[ -z "$ANDROID_NDK_HOME" ]]; then
  ANDROID_SDK_ROOT="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"
  if [[ -n "$ANDROID_SDK_ROOT" && -d "$ANDROID_SDK_ROOT/ndk" ]]; then
    ANDROID_NDK_HOME="$(find "$ANDROID_SDK_ROOT/ndk" -mindepth 1 -maxdepth 1 -type d -print | sort -V | tail -n 1)"
  fi
fi
[[ -n "$ANDROID_NDK_HOME" ]] || fail "Set ANDROID_NDK_HOME, or install an NDK under ANDROID_SDK_ROOT/ndk (ANDROID_HOME is also supported)."
[[ -d "$ANDROID_NDK_HOME" ]] || fail "Android NDK directory does not exist: $ANDROID_NDK_HOME"
export ANDROID_NDK_HOME
ANDROID_SDK_ROOT="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"
if [[ -z "$ANDROID_SDK_ROOT" && "$(basename "$(dirname "$ANDROID_NDK_HOME")")" == "ndk" ]]; then
  ANDROID_SDK_ROOT="$(dirname "$(dirname "$ANDROID_NDK_HOME")")"
fi
if [[ -n "$ANDROID_SDK_ROOT" ]]; then
  export ANDROID_SDK_ROOT
  export ANDROID_HOME="${ANDROID_HOME:-$ANDROID_SDK_ROOT}"
fi
TOOLCHAIN="$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake"
[[ -f "$TOOLCHAIN" ]] || fail "Android NDK toolchain not found: $TOOLCHAIN"
[[ -n "$ANDROID_SDK_ROOT" && -d "$ANDROID_SDK_ROOT/platforms" ]] || fail "Android SDK root/platforms not found. Set ANDROID_SDK_ROOT or ANDROID_HOME."

# Audit every private game input before cloning large dependencies or
# bootstrapping vcpkg. The audit is local-only and never uploads game data.
AUDIT_ARGS=()
if [[ -n "${FIVEINVADER_RESOURCES_DIR:-}" ]]; then
  # Resolve relative paths once against the repository root so the Python
  # audit and CMake (whose source directory is FiveInvader/) use the same
  # resource directory.
  FIVEINVADER_RESOURCES_DIR="$(python3 -c 'import os, sys; p=sys.argv[1]; root=sys.argv[2]; print(os.path.abspath(p if os.path.isabs(p) else os.path.join(root, p)))' "$FIVEINVADER_RESOURCES_DIR" "$ROOT")"
  export FIVEINVADER_RESOURCES_DIR
  [[ -d "$FIVEINVADER_RESOURCES_DIR" ]] || fail "FIVEINVADER_RESOURCES_DIR does not exist: $FIVEINVADER_RESOURCES_DIR"
  AUDIT_ARGS+=(--resources-dir "$FIVEINVADER_RESOURCES_DIR")
fi
python3 "$ROOT/tools/check_gta5_android_inputs.py" --root "$ROOT" "${AUDIT_ARGS[@]}" || fail "GTA V private inputs are incomplete; see the full audit above."

# Confirm that the staged XEX2 belongs to GTA V, not merely that it has an
# XEX2 header. xex2ool info reads metadata without modifying the private file.
XEX2OOL_BIN="${XEX2OOL:-xex2ool}"
command -v "$XEX2OOL_BIN" >/dev/null 2>&1 || fail "xex2ool is required to verify GTA V Title ID 545408A7. Set XEX2OOL to its executable path."
XEX_INFO="$(mktemp)"
if ! "$XEX2OOL_BIN" info "$ROOT/FiveInvaderLib/private/default.xex" >"$XEX_INFO" 2>&1; then
  cat "$XEX_INFO" >&2
  rm -f "$XEX_INFO"
  fail "xex2ool could not read the staged XEX2 metadata."
fi
if ! grep -Eiq '545408a7|0x545408a7' "$XEX_INFO"; then
  cat "$XEX_INFO" >&2
  rm -f "$XEX_INFO"
  fail "Staged XEX2 does not identify GTA V Title ID 545408A7."
fi
rm -f "$XEX_INFO"
printf 'GTA V XEX2 Title ID: 545408A7 (verified)\\n'

python3 "$ROOT/tools/check_gta5_recomp_config.py" || fail "GTA V XenonRecomp configuration is invalid."

# This fork has .gitmodules entries whose gitlink records are absent from its
# tree. Fetch only the dependencies needed by the Android build.
for path in \
  tools/XenonRecomp \
  tools/XenosRecomp \
  thirdparty/vcpkg \
  thirdparty/msdf-atlas-gen \
  thirdparty/SDL \
  thirdparty/SDL_mixer \
  thirdparty/plume \
  thirdparty/ffmpeg-core \
  thirdparty/GameNetworkingSockets \
  thirdparty/ddspp \
  thirdparty/stb \
  thirdparty/concurrentqueue \
  thirdparty/magic_enum \
  thirdparty/imgui \
  thirdparty/implot \
  thirdparty/json \
  thirdparty/unordered_dense
do
  if [[ -e "$path/.git" || -f "$path/CMakeLists.txt" ]]; then
    continue
  fi

  module_key="$(git config -f .gitmodules --get-regexp '^submodule\..*\.path$' | awk -v wanted="$path" '$2 == wanted { print $1; exit }' || true)"
  [[ -n "$module_key" ]] || fail "No .gitmodules entry exists for required dependency: $path"
  module_name="$(printf '%s' "$module_key" | sed -e 's/^submodule\.//' -e 's/\.path$//')"
  module_url="$(git config -f .gitmodules --get "submodule.$module_name.url" || true)"
  [[ -n "$module_url" ]] || fail "No URL is configured for dependency: $path"

  mkdir -p "$(dirname "$path")"
  if [[ -d "$path" ]] && [[ -n "$(find "$path" -mindepth 1 -maxdepth 1 -print -quit)" ]]; then
    fail "Dependency path exists but is not initialized as a git checkout: $path"
  fi

  printf 'Fetching %s from %s...\n' "$path" "$module_url"
  case "$path" in
    thirdparty/SDL|thirdparty/SDL_mixer)
      # This codebase uses SDL2; the default branches of these repos are SDL3.
      git clone --depth 1 --recurse-submodules --branch SDL2 "$module_url" "$path" || fail "Failed to fetch dependency: $path"
      ;;
    *)
      git clone --depth 1 --recurse-submodules "$module_url" "$path" || fail "Failed to fetch dependency: $path"
      ;;
  esac
done

# vcpkg manifest mode requires the exact builtin-baseline recorded in
# vcpkg.json; a shallow default-branch clone does not contain that commit.
VCPKG_BASELINE="$(python3 -c 'import json; print(json.load(open("vcpkg.json", encoding="utf-8"))["builtin-baseline"])')"
if ! git -C "$ROOT/thirdparty/vcpkg" cat-file -e "$VCPKG_BASELINE^{commit}" 2>/dev/null; then
  git -C "$ROOT/thirdparty/vcpkg" fetch --depth=1 origin "$VCPKG_BASELINE"
fi
git -C "$ROOT/thirdparty/vcpkg" checkout --detach "$VCPKG_BASELINE"

# The default DXC submodule branch contains x64 binaries only. Use its ARM64
# Linux build on AArch64 hosts such as the Android/Termux environment.
DXC_DIR="$ROOT/tools/XenosRecomp/thirdparty/dxc-bin"
case "$(uname -m)" in
  aarch64|arm64)
    if [[ -e "$DXC_DIR/.git" ]]; then
      git -C "$DXC_DIR" fetch --depth=1 origin test/arm64-dxc
      git -C "$DXC_DIR" checkout --detach FETCH_HEAD
    fi
    ;;
esac

if [[ ! -x "$ROOT/thirdparty/vcpkg/vcpkg" ]]; then
  [[ -f "$ROOT/thirdparty/vcpkg/bootstrap-vcpkg.sh" ]] || fail "vcpkg bootstrap script is missing."
  (cd "$ROOT/thirdparty/vcpkg" && ./bootstrap-vcpkg.sh -disableMetrics)
fi


python3 - <<'PY'
import ctypes.util
if not ctypes.util.find_library("zstd"):
    raise SystemExit("Host libzstd is required for resource embedding; install libzstd1.")
PY
python3 tools/patch_plume_android.py
python3 tools/patch_ffmpeg_android.py
CMAKE_CONFIGURE_ARGS=()
if [[ -n "${FIVEINVADER_RESOURCES_DIR:-}" ]]; then
  CMAKE_CONFIGURE_ARGS+=("-DFIVEINVADER_RESOURCES_DIR=$FIVEINVADER_RESOURCES_DIR")
fi
cmake --preset android-arm64 "${CMAKE_CONFIGURE_ARGS[@]}"
cmake --build --preset android-arm64 --target FiveInvader

BUILD_DIR="$ROOT/out/build/android-arm64"
JNI_DIR="$ROOT/android-app/app/src/main/jniLibs/arm64-v8a"
MAIN_LIB="$(find "$BUILD_DIR" -type f -name 'libmain.so' -print -quit)"
SDL_LIB="$(find "$BUILD_DIR" -type f -name 'libSDL2.so' -print -quit)"
CXX_LIB="$(find "$ANDROID_NDK_HOME/toolchains/llvm/prebuilt" -type f -path '*/sysroot/usr/lib/aarch64-linux-android/libc++_shared.so' -print -quit 2>/dev/null || true)"
[[ -s "$MAIN_LIB" ]] || fail "libmain.so was not produced by the native build."
[[ -s "$SDL_LIB" ]] || fail "libSDL2.so was not produced; SDLActivity requires the SDL2 shared runtime."
[[ -s "$CXX_LIB" ]] || fail "libc++_shared.so was not found in the Android NDK."

# Stage into a clean directory so stale libraries from previous builds
# cannot leak into the APK.
mkdir -p "$ROOT/out"
STAGING_DIR="$(mktemp -d "$ROOT/out/android-jniLibs.XXXXXX")"
cleanup_staging() { [[ -n "${STAGING_DIR:-}" && -d "$STAGING_DIR" ]] && rm -rf "$STAGING_DIR"; }
trap cleanup_staging EXIT

cp "$MAIN_LIB" "$STAGING_DIR/libmain.so"
cp "$CXX_LIB" "$STAGING_DIR/libc++_shared.so"

# Package every Android-ABI shared library produced by CMake and vcpkg.
# Exclude host-tool outputs and reject non-AArch64 ELF files before packaging.
for library_root in "$BUILD_DIR" "$ROOT/out/vcpkg_installed/arm64-android/bin"; do
  [[ -d "$library_root" ]] || continue
  while IFS= read -r -d '' shared_lib; do
    case "$shared_lib" in
      "$BUILD_DIR"/host-tools/*) continue ;;
    esac
    library_name="$(basename "$shared_lib")"
    [[ "$library_name" == "libmain.so" || "$library_name" == "libc++_shared.so" ]] && continue
    destination="$STAGING_DIR/$library_name"
    if [[ -e "$destination" ]]; then
      cmp -s "$shared_lib" "$destination" || fail "Conflicting Android shared libraries have the same name: $library_name"
    else
      cp "$shared_lib" "$destination"
    fi
  done < <(find "$library_root" -type f -name '*.so' -print0)
done

[[ -s "$STAGING_DIR/libSDL2.so" ]] || cp "$SDL_LIB" "$STAGING_DIR/libSDL2.so"
[[ -s "$STAGING_DIR/libSDL2.so" ]] || fail "SDL2 shared runtime was not staged."

READELF="$(find "$ANDROID_NDK_HOME/toolchains/llvm/prebuilt" -type f -name llvm-readelf -perm -u+x -print -quit 2>/dev/null || true)"
[[ -x "$READELF" ]] || fail "Android NDK llvm-readelf was not found; cannot verify packaged ABI."
while IFS= read -r -d '' staged_lib; do
  "$READELF" -h "$staged_lib" | grep -q 'Machine:.*AArch64' || fail "Non-ARM64 or invalid ELF library in APK staging: $(basename "$staged_lib")"
done < <(find "$STAGING_DIR" -maxdepth 1 -type f -name '*.so' -print0)

# Validate the complete DT_NEEDED closure before replacing the app's JNI libs.
python3 "$ROOT/tools/check_android_elf_dependencies.py" \
  --readelf "$READELF" "$STAGING_DIR" || fail "Android shared-library dependency validation failed."

rm -rf "$JNI_DIR"
mkdir -p "$(dirname "$JNI_DIR")"
mv "$STAGING_DIR" "$JNI_DIR"
STAGING_DIR=""
gradle --no-daemon -p "$ROOT/android-app" assembleDebug
APK="$ROOT/android-app/app/build/outputs/apk/debug/app-debug.apk"
[[ -s "$APK" ]] || fail "Gradle finished without producing the expected debug APK."
mkdir -p "$ROOT/out/apk"
cp "$APK" "$ROOT/out/apk/FiveInvader-android-arm64-debug.apk"
printf '\nAndroid ARM64 debug APK created: out/apk/FiveInvader-android-arm64-debug.apk\n'
