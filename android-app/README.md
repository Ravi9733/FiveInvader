# FiveInvader Android packaging

This Gradle application packages the Android ARM64 native libraries produced by
`scripts/build-android-arm64.sh`. It uses the SDL2 Java activity and resources
from the SDL2 submodule checkout at `thirdparty/SDL`.

Build prerequisites:
- Android SDK with platform 35 and build-tools installed
- Android Gradle Plugin 8.6.1-compatible Gradle (8.7 or newer)
- Android NDK and the dependencies required by the native build
- A local, legally obtained GTA V Xbox 360 `default.xex` at
  `FiveInvaderLib/private/default.xex`

Run `bash scripts/build-android-arm64.sh` from the repository root. The script
builds the ARM64 native library, stages `libmain.so`, `libSDL2.so`, and
`libc++_shared.so`, then invokes Gradle to assemble the debug APK.

The APK is only an Android bring-up package until a real game-data install and
device gameplay test pass. Keep proprietary game executables and assets out of Git.
