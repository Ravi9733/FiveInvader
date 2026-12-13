#!/data/data/com.termux/files/usr/bin/bash
# Convert a locally owned GTA V retail XEX2 into the decrypted/decompressed
# PE image expected by this branch. Never uploads game data.
set -euo pipefail

INPUT="${1:-}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TOOL="${XEX2OOL:-xex2ool}"
PRIVATE="$ROOT/FiveInvaderLib/private"
OUTPUT="$PRIVATE/default.xex"
TMP="$ROOT/.xex-prepare-tmp"

if [[ -z "$INPUT" || ! -f "$INPUT" ]]; then
  echo "Usage: $0 /path/to/GTA-V/default.xex" >&2
  exit 2
fi
if ! command -v "$TOOL" >/dev/null 2>&1; then
  echo "xex2ool not found. Build/download the xex2ool-android-arm64 workflow artifact first." >&2
  exit 3
fi
if [[ "$(od -An -tx1 -N4 "$INPUT" | tr -d ' \n')" != "58455832" ]]; then
  echo "Input is not an XEX2 container (expected XEX2 magic)." >&2
  exit 4
fi

mkdir -p "$TMP" "$PRIVATE"
rm -f "$TMP/info.txt" "$TMP/default.pe"
echo "=== XEX metadata (confirm Title ID 545408A7) ==="
"$TOOL" info "$INPUT" | tee "$TMP/info.txt"
if ! grep -Eiq '545408a7|0x545408a7' "$TMP/info.txt"; then
  echo "Could not confirm GTA V Title ID 545408A7; refusing conversion." >&2
  exit 5
fi

echo "=== Extracting decrypted + decompressed PE ==="
"$TOOL" basefile "$INPUT" -o "$TMP/default.pe"
python - "$TMP/default.pe" <<'PY'
import os, struct, sys
p=sys.argv[1]
with open(p,'rb') as f:
    h=f.read(4096)
if len(h)<0x40 or h[:2] != b'MZ':
    raise SystemExit("FAIL: output is not an MZ/PE image")
off=struct.unpack_from("<I",h,0x3c)[0]
if off+4>len(h) or h[off:off+4] != b"PE\0\0":
    raise SystemExit("FAIL: missing PE signature")
size=os.path.getsize(p)
if size < 1024*1024:
    raise SystemExit(f"FAIL: PE output unexpectedly small ({size} bytes)")
print(f"PE validation passed: {size:,} bytes; MZ + PE signatures present")
PY

# Copy only after every validation succeeds. The repo config names this input
# default.xex although xex2ool basefile emits the decrypted/decompressed PE.
install -m 600 "$TMP/default.pe" "$OUTPUT"
echo "READY: $OUTPUT"
echo "This file is local/private. Do NOT git add or upload it."
