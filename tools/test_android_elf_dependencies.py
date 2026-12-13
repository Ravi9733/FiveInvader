#!/usr/bin/env python3
"""Regression tests for the Android staged shared-library dependency checker."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "tools/check_android_elf_dependencies.py"


class AndroidElfDependencyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.libs = self.root / "libs"
        self.libs.mkdir()
        self.readelf = self.root / "llvm-readelf"
        self.readelf.write_text(
            "#!/usr/bin/env python3\n"
            "import pathlib, sys\n"
            "name = pathlib.Path(sys.argv[-1]).name\n"
            "if '-d' in sys.argv:\n"
            "    deps = pathlib.Path(sys.argv[-1] + '.needed').read_text().splitlines() if pathlib.Path(sys.argv[-1] + '.needed').exists() else []\n"
            "    for dep in deps: print(' 0x00000001 (NEEDED) Shared library: [' + dep + ']')\n"
            "    sys.exit(0)\n"
        )
        self.readelf.chmod(0o755)

    def add_library(self, name, dependencies=()):
        library = self.libs / name
        library.write_bytes(b"test-elf-placeholder")
        Path(str(library) + ".needed").write_text("\n".join(dependencies))
        return library

    def run_checker(self):
        return subprocess.run(
            [sys.executable, str(CHECKER), "--readelf", str(self.readelf), str(self.libs)],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )

    def test_packaged_dependency_and_android_system_dependency_pass(self):
        self.add_library("libmain.so", ["libengine.so", "liblog.so"])
        self.add_library("libengine.so", ["libc.so"])
        result = self.run_checker()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Verified DT_NEEDED closure for 2", result.stdout)

    def test_missing_dependency_fails_with_owner_and_name(self):
        self.add_library("libmain.so", ["libmissing_game_dep.so"])
        result = self.run_checker()
        self.assertEqual(result.returncode, 1)
        self.assertIn("libmain.so requires libmissing_game_dep.so", result.stderr)

    def test_unreadable_elf_fails_closed(self):
        self.add_library("libmain.so")
        broken = self.root / "broken-readelf"
        broken.write_text("#!/bin/sh\necho 'invalid ELF' >&2\nexit 1\n")
        broken.chmod(0o755)
        result = subprocess.run(
            [sys.executable, str(CHECKER), "--readelf", str(broken), str(self.libs)],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("cannot inspect libmain.so", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
