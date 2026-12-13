#!/usr/bin/env python3
"""Validate the pinned GTA V XenonRecomp output layout before native compilation."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

EXPECTED_CHUNK_COUNT = 374
REQUIRED_FUNCTIONS = {
    337: ("sub_836B3A50", "sub_836B3B40"),
    316: ("sub_8354EF98",),
    269: ("sub_8321D9F8",),
    109: ("sub_829BFB30",),
}


def validate(ppc_dir: Path) -> list[str]:
    errors: list[str] = []
    chunks: dict[int, Path] = {}
    for path in ppc_dir.glob("ppc_recomp.*.cpp"):
        match = re.fullmatch(r"ppc_recomp\.(\d+)\.cpp", path.name)
        if match:
            index = int(match.group(1))
            if index in chunks:
                errors.append(f"duplicate chunk index {index}")
            chunks[index] = path

    expected = set(range(EXPECTED_CHUNK_COUNT))
    actual = set(chunks)
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    if missing:
        errors.append("missing generated chunks: " + ", ".join(map(str, missing[:30])))
    if extra:
        errors.append("unexpected generated chunks: " + ", ".join(map(str, extra[:30])))

    for index, path in sorted(chunks.items()):
        if index in expected and path.stat().st_size == 0:
            errors.append(f"generated chunk is empty: {path.name}")

    for index, symbols in REQUIRED_FUNCTIONS.items():
        path = chunks.get(index)
        if path is None:
            continue
        content = path.read_text(encoding="utf-8", errors="replace")
        for symbol in symbols:
            marker = f"__imp__{symbol}"
            if marker not in content:
                errors.append(f"{path.name} is missing required patch target {symbol}")

    if not (ppc_dir / "ppc_config.h").is_file():
        errors.append("missing generated header: ppc_config.h")
    if not (ppc_dir / "ppc_context.h").is_file():
        errors.append("missing generated header: ppc_context.h")
    if not (ppc_dir / "ppc_recomp_shared.h").is_file():
        errors.append("missing generated header: ppc_recomp_shared.h")
    if not (ppc_dir / "ppc_func_mapping.cpp").is_file():
        errors.append("missing generated source: ppc_func_mapping.cpp")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ppc-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "FiveInvaderLib/ppc",
    )
    args = parser.parse_args()
    errors = validate(args.ppc_dir)
    if errors:
        print("GTA V PPC generation validation: BLOCKED", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    print(
        f"GTA V PPC generation validation: PASS "
        f"({EXPECTED_CHUNK_COUNT} contiguous chunks; required patch targets present)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
