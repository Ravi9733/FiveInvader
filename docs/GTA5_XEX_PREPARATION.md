# Preparing the local GTA V Xbox 360 executable

This guide covers the private input required by the `android-arm64-port` build. It deliberately keeps all game data on the owner's device: **never commit, attach to an issue, or upload `default.xex` or extracted game assets to this repository.**

## Why the retail disc file is not ready

The `default.xex` files extracted from the retail discs are XEX2 containers. A file beginning with the XEX2 magic (`XEX2`) is not proof that it is ready for XenonRecomp. Retail files can still be encrypted and compressed; the Android build's GTA5 config explicitly expects a decrypted/decompressed executable.

The two disc copies can differ. Do not assume Disc 1 and Disc 2 executables are interchangeable; inspect both and retain the one whose title/build metadata matches the GTA V configuration being used.

## Inspect before converting

Use a trusted XEX2 inspection tool locally:

```sh
xex2ool info "/path/to/default.xex"
```

Record the reported title ID, encryption state, compression type, and execution metadata. GTA V's Xbox 360 title ID is `545408A7`. Stop if the title ID does not match.

## Produce a decrypted/decompressed base image

The `xex2ool` tool from [landaire/acceleration](https://github.com/landaire/acceleration) provides a `basefile` operation that decrypts and decompresses an XEX2 executable into its base image:

```sh
xex2ool basefile "/path/to/default.xex" -o "$HOME/gta5-default-base.pe"
```

Do not substitute a decompress-only operation for this step: decompression alone does not remove retail encryption.

The output is a PE/base image, not necessarily an XEX2 container. Inspect it locally (for example with `file` and the tool's own validation) and verify that the exact XenonRecomp revision used by this branch accepts that output format. Do not merely rename an unverified file to `default.xex`.

## Install as a private build input

Only after the output format has been verified against XenonRecomp, place the accepted decrypted/decompressed artifact at:

```
FiveInvaderLib/private/default.xex
```

This path is intentionally ignored by Git. Confirm that `git status --short` does not list the executable before pushing any changes.

## Current build boundary

The Android build script checks for the private input before fetching large submodules, but presence/size alone cannot prove that an executable is decrypted or compatible. The full native build, XenonRecomp generation, APK assembly, and physical-device gameplay still require separate verification. A successful Java/resource scaffold CI run is not an APK or gameplay validation.
