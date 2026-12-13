#!/usr/bin/env python3
"""Tests for the local-only GTA V Android input audit."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().with_name("check_gta5_android_inputs.py")


class InputAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.resources = self.root / "FiveInvaderResources"

    def run_audit(self, resources_dir=None):
        command = [sys.executable, str(SCRIPT), "--root", str(self.root)]
        if resources_dir is not None:
            command.extend(["--resources-dir", str(resources_dir)])
        return subprocess.run(
            command,
            text=True, capture_output=True, check=False,
        )

    def stage_all(self):
        xex = self.root / "FiveInvaderLib/private/default.xex"
        xex.parent.mkdir(parents=True)
        xex.write_bytes(b"XEX2-private-test-fixture")
        from check_gta5_android_inputs import REQUIRED_RESOURCES
        for relative in REQUIRED_RESOURCES:
            path = self.resources / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            magic = {".dds": b"DDS ", ".bmp": b"BM", ".ogg": b"OggS"}.get(path.suffix, b"")
            path.write_bytes(magic + b"test-resource")

    def test_reports_all_missing_inputs(self):
        result = self.run_audit()
        self.assertEqual(result.returncode, 1)
        self.assertIn("XEX2 staged: NO", result.stdout)
        self.assertIn("images/installer/gta5_logo.dds", result.stdout)
        self.assertIn("Input audit: BLOCKED", result.stdout)

    def test_complete_local_inputs_pass(self):
        self.stage_all()
        result = self.run_audit()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Input audit: READY", result.stdout)

    def test_external_resource_directory_is_supported(self):
        self.stage_all()
        external = self.root / "private-assets" / "gta-v"
        external.parent.mkdir(parents=True)
        self.resources.rename(external)
        result = self.run_audit(external)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Input audit: READY", result.stdout)

    def test_wrong_executable_magic_is_rejected(self):
        self.stage_all()
        xex = self.root / "FiveInvaderLib/private/default.xex"
        xex.write_bytes(b"MZ" + bytes(64))
        result = self.run_audit()
        self.assertEqual(result.returncode, 1)
        self.assertIn("invalid XEX2 magic", result.stdout)
        self.assertIn("Input audit: BLOCKED", result.stdout)

    def test_invalid_resource_signature_is_rejected(self):
        self.stage_all()
        from check_gta5_android_inputs import REQUIRED_RESOURCES
        bad = self.resources / next(p for p in REQUIRED_RESOURCES if p.endswith(".dds"))
        bad.write_bytes(b"not a DDS texture")
        result = self.run_audit()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Invalid resource file signatures", result.stdout)
        self.assertIn(str(bad.relative_to(self.resources)), result.stdout)

    def test_empty_resource_is_missing(self):
        self.stage_all()
        from check_gta5_android_inputs import REQUIRED_RESOURCES
        (self.resources / REQUIRED_RESOURCES[0]).write_bytes(b"")
        result = self.run_audit()
        self.assertEqual(result.returncode, 1)
        self.assertIn(REQUIRED_RESOURCES[0], result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
