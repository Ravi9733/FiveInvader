#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

command -v cmake >/dev/null || fail "CMake is required."
command -v ninja >/dev/null || fail "Ninja is required."
command -v python3 >/dev/null || fail "Python 3 is required."

: "${ANDROID_NDK_HOME:?`ANDROID_NDK_HOME` must point to an installed Android NDK}"
TOOLCHAIN="$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake"
[[ -f "$TOOLCHAIN" ]] || fail "Android NDK toolchain not found: $TOOLCHAIN"

# CMake consumes these paths as git submodules. Never silently configure with
# empty placeholder directories: report every absent dependency before building.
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
missing=()
for path in "${required[@]}"; do
  if [[ ! -f "$path/CMakeLists.txt" && ! -f "$path/.git" ]]; then
    missing+=("$path")
  fi
done
if (("${#missing[@]}")); then
  printf 'Missing/uninitialized submodules:\n' >&2
  printf '  - %s\n' "${missing[@]}" >&2
  printf '\nRun `git submodule update --init --recursive` from the repository root, then rerun this script.\n' >&2
  exit 2
fi

XEX="$ROOT/FiveInvaderLib/private/default.xex"
[[ -s "$XEX" ]] || fail "Required local GTA V Xbox 360 executable missing: $XEX (do not commit or upload it)."

if [[ ! -d "$ROOT/FiveInvaderResources" ]]; then
  printf 'WARNING: FiveInvaderResources is absent; verify resource requirements before expecting a complete game build.\n' >&2
fi

cmake --preset android-arm64
cmake --build --preset android-arm64 --target FiveInvader
printf '\nNative ARM64 library build completed. This script does not create an APK.\n'
