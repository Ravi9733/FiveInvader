# GTA V Android UI resources

FiveInvader embeds a small, explicit set of launcher/installer UI assets at CMake build time. These are separate from the GTA V executable and RPF game data. The current source tree does not contain a verified GTA V resource pack: `SanRecompResources` points to MarathonRecompResources and is not a substitute.

## Local resource directory

Keep the resource pack outside Git and supply its directory at build time. It must contain the exact files listed by `tools/check_gta5_android_inputs.py` (34 files, including the GTA V/DLC installer logos, common UI textures, font atlas, installer music, and UI sounds).

For example:

```sh
export FIVEINVADER_RESOURCES_DIR="/absolute/path/to/FiveInvaderResources"
python3 tools/check_gta5_android_inputs.py --resources-dir "$FIVEINVADER_RESOURCES_DIR"
bash scripts/build-android-arm64.sh
```

The build script passes this directory to both the local input audit and CMake. Relative values are resolved against the repository root once, so both tools use the same directory. Without the environment variable, the default remains the repository-adjacent `FiveInvaderResources/` directory. The equivalent CMake cache option is `-DFIVEINVADER_RESOURCES_DIR=/absolute/path/to/FiveInvaderResources`.

Do not rename unrelated assets to satisfy the manifest, use MarathonRecomp artwork as GTA V artwork, or commit proprietary game files/assets to this public repository. The audit checks presence, non-zero size, and basic DDS/BMP/Ogg file signatures; it does not prove visual correctness, that textures belong to GTA V, or asset licensing. A verified, legitimate source for the GTA V-specific pack is still required before the native Android build can proceed.
