# Preparing the local GTA V Xbox 360 executable

This guide covers the private input required by the `android-arm64-port` build. It deliberately keeps all game data on the owner's device: **never commit, attach to an issue, or upload `default.xex` or extracted game assets to this repository.**

## Use the original XEX2 container

The retail `default.xex` files extracted from the discs are XEX2 containers. Do not run `xex2ool basefile` and pass its output to XenonRecomp: that operation emits a PE/base image, while this XenonRecomp revision's loader expects an XEX2 container (or supported ELF input).

The checked-in XenonRecomp source confirms that `Image::ParseImage` routes XEX2 magic to `Xex2LoadImage`. That loader handles the retail AES encryption and the supported NONE/BASIC/NORMAL compression modes itself. Therefore, preserve the original retail XEX2 bytes and let XenonRecomp perform its own loading/decryption/decompression. The `xex2ool` tool is used here only to inspect metadata and confirm the title ID.

The two disc copies can differ. Do not assume Disc 1 and Disc 2 executables are interchangeable; inspect both and use the copy whose title/build metadata matches the game configuration.

## Inspect before staging

Build the ARM64 Android tool by running the **Build Android ARM64 XEX2 tool** workflow from the Actions tab (`workflow_dispatch`), then download its `xex2ool-android-arm64` artifact. Keep the executable locally and either put it on `PATH` as `xex2ool` or set `XEX2OOL=/absolute/path/to/xex2ool` for the build scripts.

Use the locally built `xex2ool` tool:

```sh
xex2ool info "/path/to/default.xex"
```

Confirm the reported title ID is `545408A7`. Stop if it does not match.

## Audit all Android build inputs

Before the full Android build, run this local-only audit from the repository root:

```sh
python3 tools/check_gta5_android_inputs.py
```

It reports whether `FiveInvaderLib/private/default.xex` is staged and lists every missing or empty file in `FiveInvaderResources/` in one pass. The Android build script runs the same audit before downloading submodules or bootstrapping vcpkg, then independently checks the staged executable's Title ID with `xex2ool info`. The audit never reads or uploads game data.

## Stage the original XEX2 privately

From the repository root:

```sh
bash scripts/prepare-gta5-xex.sh "/path/to/default.xex"
```

The script checks XEX2 magic, minimum file size, and the GTA V title ID reported by `xex2ool info`, then copies the original file byte-for-byte to:

```
FiveInvaderLib/private/default.xex
```

It does not modify the source file and does not upload game data. The path is intentionally excluded from Git. Confirm that `git status --short` does not list the executable before pushing any changes.

## Current build boundary

Staging confirms only that the input is an XEX2 container with the expected title ID. The complete XenonRecomp analysis may still expose unsupported metadata, instruction, or game-specific jump-table issues. The full native build, APK assembly, and physical-device gameplay require separate verification. A successful Java/resource scaffold CI run is not an APK or gameplay validation.
