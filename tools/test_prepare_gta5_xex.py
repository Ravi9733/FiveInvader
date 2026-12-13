#!/usr/bin/env python3
"""Offline regression tests for the local-only GTA V XEX preparation gate."""
import os
import pathlib
import struct
import subprocess
import tempfile

SOURCE = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "prepare-gta5-xex.sh"


def make_pe(path: pathlib.Path) -> None:
    data = bytearray(2 * 1024 * 1024)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    data[0x80:0x84] = b"PE\0\0"
    path.write_bytes(data)


def run_case(title_ok: bool, pe_ok: bool) -> tuple[subprocess.CompletedProcess, pathlib.Path]:
    with tempfile.TemporaryDirectory(prefix="fiveinvader-xex-test-") as td:
        root = pathlib.Path(td) / "repo"
        (root / "scripts").mkdir(parents=True)
        (root / "FiveInvaderLib").mkdir()
        script = root / "scripts" / "prepare-gta5-xex.sh"
        script.write_bytes(SOURCE.read_bytes())
        script.chmod(0o755)
        fixture = pathlib.Path(td) / "input.xex"
        fixture.write_bytes(b"XEX2" + bytes(256))
        pe = pathlib.Path(td) / "fixture.pe"
        if pe_ok:
            make_pe(pe)
        else:
            pe.write_bytes(b"not a PE" + bytes(2 * 1024 * 1024))
        tool = pathlib.Path(td) / "fake-xex2ool"
        title = "545408A7" if title_ok else "12345678"
        tool.write_text(
            "#!/usr/bin/env bash\n"
            'if [[ "$1" == info ]]; then echo "Title ID: ' + title + '"; exit 0; fi\n'
            'if [[ "$1" == basefile ]]; then cp "' + str(pe) + '" "$3"; exit 0; fi\n'
            "exit 9\n"
        )
        tool.chmod(0o755)
        env = os.environ.copy()
        env["XEX2OOL"] = str(tool)
        result = subprocess.run(
            ["bash", str(script), str(fixture)],
            env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        output = root / "FiveInvaderLib" / "private" / "default.xex"
        # Copy the result out before TemporaryDirectory is cleaned.
        saved = pathlib.Path(td) / "result.bin"
        if output.exists():
            saved.write_bytes(output.read_bytes())
        return result, saved


def main() -> None:
    ok, saved = run_case(True, True)
    assert ok.returncode == 0, ok.stdout
    assert saved.is_file() and saved.stat().st_size == 2 * 1024 * 1024

    wrong_title, saved = run_case(False, True)
    assert wrong_title.returncode == 5, wrong_title.stdout
    assert not saved.exists(), "wrong title ID must not produce private output"

    invalid_pe, saved = run_case(True, False)
    assert invalid_pe.returncode != 0, invalid_pe.stdout
    assert not saved.exists(), "invalid PE must not produce private output"

    print("XEX preparation gate tests passed (valid, wrong title ID, invalid PE).")


if __name__ == "__main__":
    main()
