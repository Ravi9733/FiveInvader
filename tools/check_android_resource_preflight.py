#!/usr/bin/env python3
"""Ensure CMake-embedded assets are covered by the local GTA V input audit."""
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[1]
cmake = (root / "FiveInvader/CMakeLists.txt").read_text(encoding="utf-8")
build = (root / "scripts/build-android-arm64.sh").read_text(encoding="utf-8")
audit_path = root / "tools/check_gta5_android_inputs.py"
audit = audit_path.read_text(encoding="utf-8")

embedded = set(re.findall(
    r'SOURCE_FILE\\s+"?\\$\\{RESOURCES_SOURCE_PATH\\}/([^"\\s)]+)',
    cmake,
))
match = re.search(
    r"REQUIRED_RESOURCES\\s*=\\s*\\((.*?)\\n\\)",
    audit,
    re.S,
)
if not match:
    raise SystemExit("FAIL: REQUIRED_RESOURCES manifest was not found.")
checked = set(re.findall(r'"([A-Za-z0-9_./-]+\\.(?:bin|dds|bmp|ogg))"', match.group(1)))

missing = sorted(embedded - checked)
stale = sorted(checked - embedded)
if missing or stale:
    if missing:
        print("FAIL: embedded resources missing from input audit:", *missing, sep="\\n  ", file=sys.stderr)
    if stale:
        print("FAIL: input audit lists resources not embedded by CMake:", *stale, sep="\\n  ", file=sys.stderr)
    raise SystemExit(1)

audit_call = 'python3 "$ROOT/tools/check_gta5_android_inputs.py"'
dependency_fetch = build.find('for path in \\\\n')
if audit_call not in build or dependency_fetch < 0 or build.find(audit_call) > dependency_fetch:
    raise SystemExit("FAIL: GTA V input audit must run before dependency downloads.")

print(f"PASS: all {len(embedded)} CMake-embedded resources are covered by the local input audit.")
