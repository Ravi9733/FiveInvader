#!/usr/bin/env python3
"""Verify that every Android ELF DT_NEEDED entry is packaged or an NDK system library."""
import argparse
import re
import subprocess
import sys
from pathlib import Path

SYSTEM_LIBRARIES = {
    "libaaudio.so", "libandroid.so", "libatomic.so", "libbinder_ndk.so",
    "libcamera2ndk.so", "libc.so", "libdl.so", "libEGL.so",
    "libGLESv1_CM.so", "libGLESv2.so", "libjnigraphics.so", "liblog.so",
    "libm.so", "libmediandk.so", "libnativewindow.so", "libOpenMAXAL.so",
    "libOpenSLES.so", "libsync.so", "libvulkan.so", "libz.so",
}
NEEDED_RE = re.compile(r"Shared library: \[(.+?)\]")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--readelf", required=True, help="Android NDK llvm-readelf executable")
    parser.add_argument("directory", type=Path, help="Directory containing staged .so files")
    args = parser.parse_args()

    libraries = sorted(args.directory.glob("*.so"))
    if not libraries:
        parser.error(f"no shared libraries found in {args.directory}")
    packaged = {item.name for item in libraries}
    missing = []
    for library in libraries:
        result = subprocess.run(
            [args.readelf, "-d", str(library)], text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        if result.returncode:
            print(f"ERROR: cannot inspect {library.name}: {result.stderr.strip()}", file=sys.stderr)
            return 2
        for needed in NEEDED_RE.findall(result.stdout):
            if needed not in packaged and needed not in SYSTEM_LIBRARIES:
                missing.append((library.name, needed))

    if missing:
        for owner, dependency in missing:
            print(f"ERROR: {owner} requires {dependency}, which is neither staged nor an Android system library.", file=sys.stderr)
        return 1
    print(f"Verified DT_NEEDED closure for {len(libraries)} Android shared libraries.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
