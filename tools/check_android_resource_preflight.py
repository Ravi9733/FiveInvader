#!/usr/bin/env python3
"""Ensure Android build preflight covers every resource embedded by FiveInvader."""
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[1]
cmake_path = root / "FiveInvader/CMakeLists.txt"
build_path = root / "scripts/build-android-arm64.sh"
cmake = cmake_path.read_text(encoding="utf-8")
build = build_path.read_text(encoding="utf-8")

embedded = set(re.findall(
    r'SOURCE_FILE\\s+"?\\$\\{RESOURCES_SOURCE_PATH\\}/([^"\\s)]+)',
    cmake,
))
match = re.search(r"for resource in \\\\?\\n(.*?)\\ndo\\n", build, re.S)
if not match:
    raise SystemExit("FAIL: Android resource preflight loop was not found.")
checked = set(re.findall(r"^\\s+([A-Za-z0-9_./-]+\\.(?:bin|dds|bmp|ogg))\\s*\\\\?$", match.group(1), re.M))

missing = sorted(embedded - checked)
stale = sorted(checked - embedded)
if missing or stale:
    if missing:
        print("FAIL: embedded resources missing from preflight:", *missing, sep="\\n  ", file=sys.stderr)
    if stale:
        print("FAIL: preflight checks resources not embedded by CMake:", *stale, sep="\\n  ", file=sys.stderr)
    raise SystemExit(1)

xex_check = build.find('[[ -s "$XEX" ]]')
resource_check = build.find('[[ -d "$RESOURCE_ROOT" ]]')
dependency_fetch = build.find('for path in \\\\')
if min(xex_check, resource_check, dependency_fetch) < 0 or not (xex_check < dependency_fetch and resource_check < dependency_fetch):
    raise SystemExit("FAIL: private game inputs must be checked before dependency downloads.")

print(f"PASS: all {len(embedded)} CMake-embedded resources are checked before dependency downloads.")
