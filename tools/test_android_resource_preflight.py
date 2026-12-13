#!/usr/bin/env python3
"""Regression tests for CMake-to-GTA V input-audit resource coverage."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CHECKER_SOURCE = Path(__file__).resolve().with_name("check_android_resource_preflight.py")


class AndroidResourcePreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "tools").mkdir()
        (self.root / "FiveInvader").mkdir()
        (self.root / "scripts").mkdir()
        (self.root / "tools/check_android_resource_preflight.py").write_text(
            CHECKER_SOURCE.read_text(encoding="utf-8"), encoding="utf-8"
        )

    def write_inputs(self, cmake_resources=("foo.bin", "bar.dds"),
                     checked_resources=("foo.bin", "bar.dds"),
                     audit_before_fetch=True):
        cmake = "".join(
            f'SOURCE_FILE "${{RESOURCES_SOURCE_PATH}}/{name}"\\n'
            for name in cmake_resources
        )
        manifest = "REQUIRED_RESOURCES = (\\n" + "".join(
            f'    "{name}",\\n' for name in checked_resources
        ) + ")\\n"
        audit_call = 'python3 "$ROOT/tools/check_gta5_android_inputs.py"\\n'
        fetch = "for path in \\\\n  dependency \\\\ndo\\n  :\\ndone\\n"
        build = audit_call + fetch if audit_before_fetch else fetch + audit_call
        (self.root / "FiveInvader/CMakeLists.txt").write_text(cmake, encoding="utf-8")
        (self.root / "tools/check_gta5_android_inputs.py").write_text(manifest, encoding="utf-8")
        (self.root / "scripts/build-android-arm64.sh").write_text(build, encoding="utf-8")

    def run_checker(self):
        return subprocess.run(
            [sys.executable, str(self.root / "tools/check_android_resource_preflight.py")],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )

    def test_exact_resource_coverage_passes(self):
        self.write_inputs()
        result = self.run_checker()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("all 2 CMake-embedded resources", result.stdout)

    def test_missing_and_stale_resources_fail(self):
        self.write_inputs(checked_resources=("foo.bin", "stale.ogg"))
        result = self.run_checker()
        self.assertEqual(result.returncode, 1)
        self.assertIn("bar.dds", result.stderr)
        self.assertIn("stale.ogg", result.stderr)

    def test_audit_must_run_before_dependency_fetch(self):
        self.write_inputs(audit_before_fetch=False)
        result = self.run_checker()
        self.assertEqual(result.returncode, 1)
        self.assertIn("input audit must run before dependency downloads", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
