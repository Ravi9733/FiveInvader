#!/usr/bin/env python3
"""Tests for the pinned GTA V PPC generated-source contract."""
from pathlib import Path
import tempfile
import unittest

from validate_gta5_ppc_generation import EXPECTED_CHUNK_COUNT, validate


class Gta5PpcGenerationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ppc = Path(self.temp.name)
        for name in (
            "ppc_config.h",
            "ppc_context.h",
            "ppc_recomp_shared.h",
            "ppc_func_mapping.cpp",
        ):
            (self.ppc / name).write_text("// generated fixture\n", encoding="utf-8")
        for index in range(EXPECTED_CHUNK_COUNT):
            (self.ppc / f"ppc_recomp.{index}.cpp").write_text(
                "// generated fixture\n", encoding="utf-8"
            )
        for index, symbols in {
            337: ("sub_836B3A50", "sub_836B3B40"),
            316: ("sub_8354EF98",),
            269: ("sub_8321D9F8",),
            109: ("sub_829BFB30",),
        }.items():
            path = self.ppc / f"ppc_recomp.{index}.cpp"
            with path.open("a", encoding="utf-8") as stream:
                for symbol in symbols:
                    stream.write(f"PPC_FUNC_IMPL(__imp__{symbol}) {{}}\n")

    def test_complete_expected_generation_passes(self):
        self.assertEqual(validate(self.ppc), [])

    def test_missing_chunk_fails(self):
        (self.ppc / "ppc_recomp.200.cpp").unlink()
        self.assertTrue(any("missing generated chunks" in e for e in validate(self.ppc)))

    def test_unexpected_chunk_fails(self):
        (self.ppc / "ppc_recomp.374.cpp").write_text("// stale\n", encoding="utf-8")
        self.assertTrue(any("unexpected generated chunks" in e for e in validate(self.ppc)))

    def test_empty_chunk_fails(self):
        (self.ppc / "ppc_recomp.100.cpp").write_text("", encoding="utf-8")
        self.assertTrue(any("is empty" in e for e in validate(self.ppc)))

    def test_missing_patch_target_fails(self):
        path = self.ppc / "ppc_recomp.337.cpp"
        path.write_text("// no expected symbols\n", encoding="utf-8")
        self.assertTrue(any("sub_836B3A50" in e for e in validate(self.ppc)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
