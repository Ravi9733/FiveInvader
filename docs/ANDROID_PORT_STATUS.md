# Android / AArch64 port status

This branch is the Android bring-up workstream for FiveInvader. It is not yet a complete Android port and does not produce a verified APK.

## Implemented on this branch

- Select Android-specific OS source files instead of desktop Linux OS sources.
- Route native diagnostics to Android logcat.
- Use SDL Android internal storage for per-install data.
- Keep process restart unsupported until Android activity lifecycle integration exists.
- Enable SDL2 Vulkan configuration for Android.
- Build the native target as a shared library named `libmain.so`, as expected by SDLActivity.
- Configure XenonRecomp as a native host build tool during Android cross-compilation; an Android-target executable cannot run on the build host.
- Skip building the XenosRecomp desktop shader compiler for Android while the GTA V shader cache remains a stub.
- Avoid desktop-only SDL window-manager queries on Android; pass the SDL window to Plume's SDL Vulkan backend.
- Treat Android as an always-fullscreen surface and avoid desktop resize/maximize behavior.

## Blocking work

- Add and validate the Android Gradle project, manifest, and SDLActivity packaging.
- Cross-compile and link every native dependency with the Android NDK. Current dependency configuration still needs Android-specific validation; Native File Dialog Extended explicitly excludes Android, and the current CMake dependency list still includes it.
- Validate Android update checks and network dependencies (CURL is still linked for update checks).
- Android installer currently accepts an explicit shared-storage path instead of the desktop native file dialog; Android Storage Access Framework integration remains future work.
- Restore the required external resource tree. The repository's `FiveInvaderResources` path is not present as a checked-in resource directory.
- Supply the project-required GTA V Xbox 360 executable at `FiveInvaderLib/private/default.xex`; it is intentionally excluded from Git.
- Verify the host-side XenonRecomp ExternalProject and the complete native target compile for `arm64-v8a`.
- Verify Android installer path entry, storage permissions, update-check URL opening, and SDL activity lifecycle on a physical device.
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

The script checks required submodules and the locally supplied `default.xex` before configuring the `android-arm64` CMake preset. Android configuration builds XenonRecomp for the host separately, then builds the target shared library for `arm64-v8a`. It does not package an APK. The native dependency list still has known Android-incompatible components, so the script is an entry point rather than a verified successful build. Do not put proprietary game executables or extracted game assets in the public repository.
