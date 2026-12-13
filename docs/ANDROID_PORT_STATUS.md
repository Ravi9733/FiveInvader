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
- Add the missing `file_to_c` resource embedder for desktop builds and a host-Python/zstd equivalent for Android cross-compilation.
- Skip building the XenosRecomp desktop shader compiler for Android while the GTA V shader cache remains a stub.
- Avoid desktop-only SDL window-manager queries on Android; pass the SDL window to Plume's SDL Vulkan backend.
- Treat Android as an always-fullscreen surface and avoid desktop resize/maximize behavior.
- Keep Android SDL window creation free of desktop fullscreen/maximize flags and skip desktop monitor-switching logic so the activity-owned Vulkan surface is not toggled during initialization.
- Add CI regression checks for the SAF JNI callback contract, exact CMake-to-preflight resource coverage, and staged Android ELF dependency closure (including packaged dependencies, Android system libraries, and fail-closed handling of unreadable ELF files).

## Blocking work

- Validate the new Android Gradle project, manifest, and SDLActivity packaging on a real Android build.
- Cross-compile and link every native dependency with the Android NDK. The build script now fetches missing submodule checkouts, uses the vcpkg `arm64-android` triplet, loads host-side XenonRecomp/XenosRecomp tools separately, and switches FFmpeg from incompatible glibc prebuilts to the Android vcpkg package; this configuration is not yet build-verified.
- Validate Android update checks and network dependencies (CURL is still linked for update checks).
- Android installer now opens the Storage Access Framework for source files and folders. Single-file selections are held open and exposed to native readers through seekable `/proc/self/fd` links (no multi-gigabyte copy); folder selection resolves local primary shared-storage folders to filesystem paths and requests All files access only when the user chooses a folder. Non-primary/cloud folder providers remain unsupported by the native filesystem bridge; manual path entry remains available.
- Supply a verified, legitimate GTA V UI resource pack. The build now accepts an external local resource directory via `FIVEINVADER_RESOURCES_DIR` (audit + CMake), but no verified GTA V pack source is included; `SanRecompResources` points to MarathonRecompResources and is not a substitute. See [GTA5_ANDROID_RESOURCES.md](GTA5_ANDROID_RESOURCES.md).
- Supply the project-required GTA V Xbox 360 executable at `FiveInvaderLib/private/default.xex`; it is intentionally excluded from Git.
- Verify the host-side XenonRecomp ExternalProject, ARM64 DXC launcher, and complete native target compile for `arm64-v8a`. The GTA V config is now checked against options actually consumed by XenonRecomp; generated output is checked for 374 contiguous chunks and required patch-target functions before native compilation. The build preflight also verifies the staged XEX2 Title ID with `xex2ool` before fetching large dependencies.
- Verify SAF file selection (including a large ISO), SAF folder selection with All files access, cancellation/error handling, Android installer parsing, update-check URL opening, and SDL activity lifecycle on a physical device.
- Validate SDL Android lifecycle, Vulkan surface/swapchain creation, input, audio, storage, and sustained rendering on a physical device.
- Confirm the game reaches an actual playable state. An installable launcher APK alone is not gameplay support.

## Verification state

The CI scaffold has passed Android Java/resource compilation and host resource-embedder checks in runs #55 and #58–#63. Runs #60–#63 also validate the Android SDL window changes and resource-preflight regression check. The ELF dependency checker now has automated positive, missing-dependency, and unreadable-ELF tests; its new CI runs #65–#66 are pending. A full native NDK link, Gradle APK assembly with the native libraries, APK install, and physical-device runtime test have not passed. Do not describe this branch as APK-ready or game-ready until those checks succeed.

## Private executable preparation

See [GTA5_XEX_PREPARATION.md](GTA5_XEX_PREPARATION.md) for the local-only inspection and conversion gate. Retail XEX2 files must not be treated as ready merely because they exist; keep all proprietary game inputs out of Git.

## Android build and packaging entry point

On a Linux host with CMake, Ninja, Python 3, Git, Gradle, Android SDK, the Android NDK, and `xex2ool` available (on `PATH` or through `XEX2OOL`):

```sh
export ANDROID_NDK_HOME=/absolute/path/to/android-ndk
export FIVEINVADER_RESOURCES_DIR=/absolute/path/to/FiveInvaderResources  # optional override
bash scripts/build-android-arm64.sh
```

The script detects the newest installed NDK under `ANDROID_SDK_ROOT/ndk` (or `ANDROID_HOME`) when `ANDROID_NDK_HOME` is unset, derives the SDK root from the NDK path when possible, verifies the private XEX2 Title ID is GTA V (`545408A7`), fetches required submodules whose gitlink entries are absent from this fork, selects SDL2 branches, bootstraps vcpkg, selects the ARM64 host DXC binary when building on AArch64, and applies Android-specific Plume Vulkan and FFmpeg patches. It then requires the user's local `default.xex` and the missing GTA V-specific resource tree, builds `libmain.so`, stages SDL2 and the NDK C++ runtime, and invokes the Gradle debug APK task.

The Android Gradle project reuses SDL2's Java activity and resources from the SDL2 checkout. The CI scaffold workflow checks shell/Python/JSON syntax, exercises the SAF/resource/ELF preflight regression tests, and compiles the Android Java/resources separately from the full native build. This is packaging scaffolding only: neither the native build nor APK assembly has been verified yet. The SAF bridge is implemented but still needs physical-device validation. The scaffold CI does not compile the native C++ target or prove the `/proc/self/fd` bridge on-device. Latest input-audit and scaffold runs #49152064188 and #49152103124 completed successfully; the new XenonRecomp configuration and generated-chunk checks are covered by the scaffold workflow. Do not put proprietary game executables or extracted game assets in the public repository.
