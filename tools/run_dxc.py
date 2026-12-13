#!/usr/bin/env python3
"""Run the host-architecture DXC binary bundled with XenosRecomp."""
from __future__ import annotations

import os
import platform
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
dxc_root = root / "tools" / "XenosRecomp" / "thirdparty" / "dxc-bin"
machine = platform.machine().lower()
if machine in ("aarch64", "arm64"):
    arch = "arm64"
elif machine in ("x86_64", "amd64"):
    arch = "x64"
else:
    raise SystemExit(f"Unsupported host architecture for DXC: {machine}")

binary = dxc_root / "bin" / arch / "dxc-linux"
library_dir = dxc_root / "lib" / arch
if not binary.is_file():
    raise SystemExit(f"Host DXC executable is missing: {binary}")

env = os.environ.copy()
old = env.get("LD_LIBRARY_PATH", "")
env["LD_LIBRARY_PATH"] = str(library_dir) + (os.pathsep + old if old else "")
os.execvpe(str(binary), [str(binary), *sys.argv[1:]], env)
