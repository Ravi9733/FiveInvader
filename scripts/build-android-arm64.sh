#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

command -v cmake >/dev/null || fail "CMake is required."
command -v ninja >/dev/null || fail "Ninja is required."
command -v python3 >/dev/null || fail "Python 3 is required."
command -v git >/dev/null || fail "Git is required to fetch repository dependencies."
command -v gradle >/dev/null || fail "Gradle is required to package the Android APK."

: "${ANDROID_NDK_HOME:?`ANDROID_NDK_HOME` must point to an installed Android NDK}"
TOOLCHAIN="$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake"
[[ -f "$TOOLCHAIN" ]] || fail "Android NDK toolchain not found: $TOOLCHAIN"

# This fork has .gitmodules entries whose gitlink records are absent from
# the tree. Fetch only the submodules needed by the Android build.
required=(
  tools/XenonRecomp
  tools/XenosRecomp
  thirdparty/vcpkg
  thirdparty/msdf-atlas-gen
  thirdparty/SDL
  thirdparty/SDL_mixer
  thirdparty/plume
  thirdparty/ffmpeg-core
  thirdparty/GameNetworkingSockets
  thirdparty/ddspp
  thirdparty/stb
  thirdparty/concurrentqueue
  thirdparty/magic_enum
  thirdparty/imgui
  thirdparty/implot
  thirdparty/json
  thirdparty/unordered_dense
)

for path in "${required[@]}"; do
  if [[ -e "$path/.git" || -f "$path/CMakeLists.txt" ]]; then
    continue
  fi

  module_key="$(git config -f .gitmodules --get-regexp '^submodule\..*\.path | awk -v wanted="$path" '$2 == wanted { print $1; exit }' || true)"
  [[ -n "$module_key" ]] || fail "No .gitmodules entry exists for required dependency: $path"
  module_name="${module_key#submodule.}"
  module_name="${module_name%.path}"
  module_url="$(git config -f .gitmodules --get "submodule.${module_name}.url" || true)"
  [[ -n "$module_url" ]] || fail "No URL is configured for dependency: $path"

  mkdir -p "$(dirname "$path")"
  if [[ -d "$path" ]] && [[ -n "$(find "$path" -mindepth 1 -maxdepth 1 -print -quit)" ]]; then
    fail "Dependency path exists but is not initialized as a git checkout: $path"
  fi
  printf 'Fetching %s from %s...\n' "$path" "$module_url"
  git clone --depth 1 --recurse-submodules "$module_url" "$path" || fail "Failed to fetch dependency: $path"
done

# The default DXC submodule branch contains x64 binaries only. Use the
# AArch64 Linux DXC binary on ARM64 hosts that build this Android target.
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

XEX="$ROOT/FiveInvaderLib/private/default.xex"
[[ -s "$XEX" ]] || fail "Required local GTA V Xbox 360 executable missing: $XEX (do not commit or upload it)."

if [[ ! -d "$ROOT/FiveInvaderResources" ]]; then
  printf 'WARNING: FiveInvaderResources is absent; verify resource requirements before expecting a complete game build.\n' >&2
fi

cmake --preset android-arm64
cmake --build --preset android-arm64 --target FiveInvader

BUILD_DIR="$ROOT/out/build/android-arm64"
JNI_DIR="$ROOT/android-app/app/src/main/jniLibs/arm64-v8a"
MAIN_LIB="$(find "$BUILD_DIR" -type f -name 'libmain.so' -print -quit)"
SDL_LIB="$(find "$BUILD_DIR" -type f -name 'libSDL2.so' -print -quit)"
CXX_LIB="$(find "$ANDROID_NDK_HOME/toolchains/llvm/prebuilt" -type f -path '*/sysroot/usr/lib/aarch64-linux-android/libc++_shared.so' -print -quit)"
[[ -s "$MAIN_LIB" ]] || fail "libmain.so was not produced by the native build."
[[ -s "$SDL_LIB" ]] || fail "libSDL2.so was not produced; SDLActivity requires the SDL2 shared runtime."
[[ -s "$CXX_LIB" ]] || fail "libc++_shared.so was not found in the Android NDK."

mkdir -p "$JNI_DIR"
cp "$MAIN_LIB" "$JNI_DIR/libmain.so"
cp "$SDL_LIB" "$JNI_DIR/libSDL2.so"
cp "$CXX_LIB" "$JNI_DIR/libc++_shared.so"

gradle --no-daemon -p "$ROOT/android-app" assembleDebug
APK="$ROOT/android-app/app/build/outputs/apk/debug/app-debug.apk"
[[ -s "$APK" ]] || fail "Gradle finished without producing the expected debug APK."
mkdir -p "$ROOT/out/apk"
cp "$APK" "$ROOT/out/apk/FiveInvader-android-arm64-debug.apk"
printf '\nAndroid ARM64 debug APK created: out/apk/FiveInvader-android-arm64-debug.apk\n'
 | awk -v wanted="$path" '$2 == wanted { print $1; exit }' || true)"
  [[ -n "$module_key" ]] || fail "No .gitmodules entry exists for required dependency: $path"
  module_name="${module_key#submodule.}"
  module_name="${module_name%.path}"
  module_url="$(git config -f .gitmodules --get "submodule.${module_name}.url" || true)"
  [[ -n "$module_url" ]] || fail "No URL is configured for dependency: $path"

  mkdir -p "$(dirname "$path")"
  if [[ -d "$path" ]] && [[ -n "$(find "$path" -mindepth 1 -maxdepth 1 -print -quit)" ]]; then
    fail "Dependency path exists but is not initialized as a git checkout: $path"
  fi
  clone_args=(--depth 1 --recurse-submodules)
  case "$path" in
    thirdparty/SDL|thirdparty/SDL_mixer)
      # The codebase links SDL2 APIs; the repositories' default branches are SDL3.
      clone_args+=(--branch SDL2)
      ;;
  esac
  printf 'Fetching %s from %s...\n' "$path" "$module_url"
  git clone "${clone_args[@]}" "$module_url" "$path" || fail "Failed to fetch dependency: $path"
done

# The default DXC submodule branch contains x64 binaries only. Use the
# AArch64 Linux DXC binary on ARM64 hosts that build this Android target.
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

XEX="$ROOT/FiveInvaderLib/private/default.xex"
[[ -s "$XEX" ]] || fail "Required local GTA V Xbox 360 executable missing: $XEX (do not commit or upload it)."

if [[ ! -d "$ROOT/FiveInvaderResources" ]]; then
  printf 'WARNING: FiveInvaderResources is absent; verify resource requirements before expecting a complete game build.\n' >&2
fi

cmake --preset android-arm64
cmake --build --preset android-arm64 --target FiveInvader
printf '\nNative ARM64 library build completed. This script does not create an APK.\n'
