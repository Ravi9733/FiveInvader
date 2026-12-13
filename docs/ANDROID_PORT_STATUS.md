# Android / AArch64 port status

This branch is the Android bring-up workstream for FiveInvader.

## First platform layer
- Select Android-specific OS source files instead of desktop Linux D-Bus code.
- Route runtime diagnostics to Android logcat.
- Use SDL Android internal storage for per-install data.
- Keep process restart unsupported until Android activity lifecycle integration exists.
- Enable SDL2 Vulkan configuration for Android.
- Report ARM64 PC, SP, LR, and general-purpose registers in native crash traces.

## Not yet implemented or verified
- Android Gradle application, SDLActivity packaging, and manifest/activity lifecycle.
- Full native dependency cross-compilation with the Android NDK.
- Android Vulkan surface/swapchain validation on a physical device.
- Touch UI, suspend/resume recovery, audio focus, and file-picker integration.
- GTA V title-screen and in-game rendering.

A successful native compile or installable APK is not evidence that GTA V is playable. Each stage must be built and tested separately.
