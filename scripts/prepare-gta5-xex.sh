#!/data/data/com.termux/files/usr/bin/bash
# Validate and stage a locally owned GTA V retail XEX2 for XenonRecomp.
# XenonRecomp's XEX2 loader handles retail AES encryption and LZX compression.
# Never uploads or modifies the user's game executable.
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
if [[ "$(wc -c < "$INPUT")" -lt 1048576 ]]; then
  echo "XEX2 input is unexpectedly small; refusing to stage." >&2
  exit 4
fi

mkdir -p "$TMP" "$PRIVATE"
rm -f "$TMP/info.txt"
echo "=== XEX metadata (confirm Title ID 545408A7) ==="
"$TOOL" info "$INPUT" | tee "$TMP/info.txt"
if ! grep -Eiq '545408a7|0x545408a7' "$TMP/info.txt"; then
  echo "Could not confirm GTA V Title ID 545408A7; refusing to stage." >&2
  exit 5
fi

# Keep the original XEX2 container intact. XenonRecomp's Image::ParseImage /
# Xex2LoadImage accepts XEX2 directly and performs retail AES + LZX loading.
# xex2ool basefile emits a PE image, which is NOT a valid XEX2 input here.
install -m 600 "$INPUT" "$OUTPUT"
cmp -s "$INPUT" "$OUTPUT" || { rm -f "$OUTPUT"; echo "Staged XEX verification failed." >&2; exit 6; }
echo "READY: $OUTPUT"
echo "Original XEX2 preserved for XenonRecomp's native decrypt/decompress loader."
echo "This file is local/private. Do NOT git add or upload it."
