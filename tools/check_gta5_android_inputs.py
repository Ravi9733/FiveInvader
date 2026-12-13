#!/usr/bin/env python3
"""Report all private GTA V inputs required before starting the Android build.

This check never reads, copies, uploads, or modifies game data. It only checks
that the owner has staged the private XEX2 file and resource files locally.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

RESOURCE_MAGIC = {".dds": b"DDS ", ".bmp": b"BM", ".ogg": b"OggS"}

REQUIRED_RESOURCES = (
    "bc_diff/button_bc_diff.bin",
    "font/im_font_atlas.bin",
    "font/im_font_atlas.dds",
    "images/achievements_menu/trophy.dds",
    "images/common/button_window.dds",
    "images/common/controller.dds",
    "images/common/libertyrecomp.dds",
    "images/common/kbm.dds",
    "images/common/main_menu1.dds",
    "images/common/main_menu7.dds",
    "images/common/main_menu8.dds",
    "images/common/main_menu9.dds",
    "images/common/arrow.dds",
    "images/common/window.dds",
    "images/common/select_arrow.dds",
    "images/installer/gta5_logo.dds",
    "images/installer/DLC/tlad_logo.dds",
    "images/installer/DLC/tbogt_logo.dds",
    "images/installer/install_001.dds",
    "images/installer/install_002.dds",
    "images/installer/install_003.dds",
    "images/installer/install_004.dds",
    "images/installer/install_005.dds",
    "images/installer/install_006.dds",
    "images/installer/install_007.dds",
    "images/installer/install_008.dds",
    "images/game_icon.bmp",
    "music/installer.ogg",
    "sounds/window_open.ogg",
    "sounds/window_close.ogg",
    "sounds/cursor2.ogg",
    "sounds/deside.ogg",
    "sounds/move.ogg",
    "sounds/main_deside.ogg",
)


def audit(root: Path, resources_dir: Path | None = None) -> dict:
    xex = root / "FiveInvaderLib/private/default.xex"
    resource_root = (resources_dir or Path(os.environ.get("FIVEINVADER_RESOURCES_DIR", root / "FiveInvaderResources"))).expanduser()
    if not resource_root.is_absolute():
        resource_root = (Path.cwd() / resource_root).resolve()
    missing = []
    invalid = []
    for relative in REQUIRED_RESOURCES:
        path = resource_root / relative
        if not path.is_file() or path.stat().st_size == 0:
            missing.append(relative)
            continue
        expected_magic = RESOURCE_MAGIC.get(path.suffix.lower())
        if expected_magic and path.open("rb").read(len(expected_magic)) != expected_magic:
            invalid.append(relative)
    xex_present = xex.is_file() and xex.stat().st_size >= 4
    xex_magic_ok = xex_present and xex.open("rb").read(4) == b"XEX2"
    return {
        "xex": {
            "path": "FiveInvaderLib/private/default.xex",
            "present": xex_present,
            "xex2_magic": xex_magic_ok,
            "size": xex.stat().st_size if xex.is_file() else 0,
        },
        "resource_root": str(resource_root),
        "resource_root_present": resource_root.is_dir(),
        "required_resource_count": len(REQUIRED_RESOURCES),
        "present_resource_count": len(REQUIRED_RESOURCES) - len(missing),
        "missing_resources": missing,
        "invalid_resources": invalid,
        "ready": xex_magic_ok and not missing and not invalid,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--resources-dir", type=Path,
                        help="local directory containing the GTA V UI assets (or set FIVEINVADER_RESOURCES_DIR)")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    args = parser.parse_args()
    result = audit(args.root.resolve(), args.resources_dir)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("GTA V Android private-input audit")
        print(f"XEX2 staged: {'yes' if result['xex']['xex2_magic'] else 'NO (missing or invalid XEX2 magic)'}")
        print(f"Resources present: {result['present_resource_count']}/{result['required_resource_count']}")
        if not result["resource_root_present"]:
            print(f"Resource directory missing: {result['resource_root']}/")
        if result["missing_resources"]:
            print("Missing or empty resources:")
            for path in result["missing_resources"]:
                print(f"  - {result['resource_root']}/{path}")
        if result["invalid_resources"]:
            print("Invalid resource file signatures:")
            for path in result["invalid_resources"]:
                print(f"  - {result['resource_root']}/{path}")
        print("Input audit: " + ("READY" if result["ready"] else "BLOCKED"))
    return 0 if result["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
