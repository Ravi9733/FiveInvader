# Android / AArch64 port status

This branch is the Android bring-up workstream for FiveInvader. It is not yet a complete Android port and does not produce a verified APK.

## Implemented on this branch

- Select Android-specific OS source files instead of desktop Linux OS sources.
- Route native diagnostics to Android logcat.
- Use SDL Android internal storage for per-install data.
- Keep process restart unsupported until Android activity lifecycle integration exists.
- Enable SDL2 Vulkan configuration for Android.
- Build the native target as a shared library named `libmain.so`, as expected by SDLActivity.
- Avoid desktop-only SDL window-manager queries on Android; pass the SDL window to Plume's SDL Vulkan backend.
- Treat Android as an always-fullscreen surface and avoid desktop resize/maximize behavior.

## Blocking work

- Add and validate the Android Gradle project, manifest, and SDLActivity packaging.
- Cross-compile and link every native dependency with the Android NDK; Linux-only dependencies must be removed or replaced.
- Restore the required external resource tree. The repository's `FiveInvaderResources` path is not present as a checked-in resource directory.
- Supply the project-required GTA V Xbox 360 executable at `FiveInvaderLib/private/default.xex`; it is intentionally excluded from Git.
- Verify the complete native target compiles for `arm64-v8a`.
- Validate SDL Android lifecycle, Vulkan surface/swapchain creation, input, audio, storage, and sustained rendering on a physical device.
- Confirm the game reaches an actual playable state. An installable launcher APK alone is not gameplay support.

## Verification state

No Android Gradle build, NDK link, APK install, or physical-device runtime test has passed yet. Do not describe this branch as APK-ready or game-ready until those checks succeed.

## Native build entry point

On a Linux host with CMake, Ninja, Python 3, and the Android NDK installed:

```sh
export ANDROID_NDK_HOME=/absolute/path/to/android-ndk
bash scripts/build-android-arm64.sh
```

The script checks required submodules and the locally supplied `default.xex` before configuring the `android-arm64` CMake preset. It builds the native `FiveInvader` shared-library target only; it does not package an APK. Do not put proprietary game executables or extracted game assets in the public repository.
