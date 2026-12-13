#!/usr/bin/env python3
"""Tests for XenonRecomp TOML option validation."""
from pathlib import Path
import tempfile
import unittest

from check_gta5_recomp_config import validate


BASE = """[main]
file_path = "../private/default.xex"
out_directory_path = "../ppc"
restgprlr_14_address = 1
savegprlr_14_address = 2
restfpr_14_address = 3
savefpr_14_address = 4
restvmx_14_address = 5
savevmx_14_address = 6
restvmx_64_address = 7
savevmx_64_address = 8
"""


class Gta5RecompConfigTests(unittest.TestCase):
    def test_supported_config_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "config.toml"
            path.write_text(BASE, encoding="utf-8")
            self.assertEqual(validate(path), [])

    def test_ignored_option_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "config.toml"
            path.write_text(BASE + "cpp_chunk_functions = 128\n", encoding="utf-8")
            self.assertTrue(any("cpp_chunk_functions" in e for e in validate(path)))

    def test_missing_register_helper_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "config.toml"
            path.write_text(BASE.replace("savevmx_64_address = 8\n", ""), encoding="utf-8")
            self.assertTrue(any("savevmx_64_address" in e for e in validate(path)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
