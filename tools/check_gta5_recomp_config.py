#!/usr/bin/env python3
"""Reject GTA5.toml options not consumed by the pinned XenonRecomp config loader."""
from __future__ import annotations

import argparse
import sys
import tomllib
from pathlib import Path

SUPPORTED_MAIN_KEYS = {
    "file_path", "patch_file_path", "patched_file_path", "out_directory_path",
    "switch_table_file_path", "skip_lr", "skip_msr", "ctr_as_local",
    "xer_as_local", "reserved_as_local", "cr_as_local",
    "non_argument_as_local", "non_volatile_as_local",
    "restgprlr_14_address", "savegprlr_14_address",
    "restfpr_14_address", "savefpr_14_address",
    "restvmx_14_address", "savevmx_14_address",
    "restvmx_64_address", "savevmx_64_address",
    "longjmp_address", "setjmp_address", "functions", "invalid_instructions",
}


def validate(path: Path) -> list[str]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    main = data.get("main")
    if not isinstance(main, dict):
        return ["missing [main] table"]
    unknown = sorted(set(main) - SUPPORTED_MAIN_KEYS)
    errors = [f"unsupported XenonRecomp option (ignored by loader): {key}" for key in unknown]
    for key in ("file_path", "out_directory_path"):
        if not main.get(key):
            errors.append(f"required [main].{key} is missing")
    for key in (
        "restgprlr_14_address", "savegprlr_14_address",
        "restfpr_14_address", "savefpr_14_address",
        "restvmx_14_address", "savevmx_14_address",
        "restvmx_64_address", "savevmx_64_address",
    ):
        if not isinstance(main.get(key), int) or main[key] <= 0:
            errors.append(f"required register-helper address is missing or invalid: {key}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "config",
        nargs="?",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "FiveInvaderLib/config/GTA5.toml",
    )
    args = parser.parse_args()
    errors = validate(args.config)
    if errors:
        print("GTA V XenonRecomp config validation: BLOCKED", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    print("GTA V XenonRecomp config validation: PASS (all options are consumed by the loader)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
