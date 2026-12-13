#!/usr/bin/env python3
"""Host-side BIN2C helper for Android cross-compilation."""
from __future__ import annotations

import ctypes
import ctypes.util
import pathlib
import sys


def fail(message: str) -> "NoReturn":
    raise SystemExit(message)


def zstd_compress(data: bytes) -> bytes:
    library_name = ctypes.util.find_library("zstd")
    if not library_name:
        fail("Host libzstd is required for Android resource embedding (install libzstd1/libzstd).")
    zstd = ctypes.CDLL(library_name)
    zstd.ZSTD_compressBound.argtypes = [ctypes.c_size_t]
    zstd.ZSTD_compressBound.restype = ctypes.c_size_t
    zstd.ZSTD_maxCLevel.argtypes = []
    zstd.ZSTD_maxCLevel.restype = ctypes.c_int
    zstd.ZSTD_compress.argtypes = [
        ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int
    ]
    zstd.ZSTD_compress.restype = ctypes.c_size_t
    zstd.ZSTD_isError.argtypes = [ctypes.c_size_t]
    zstd.ZSTD_isError.restype = ctypes.c_uint
    zstd.ZSTD_getErrorName.argtypes = [ctypes.c_size_t]
    zstd.ZSTD_getErrorName.restype = ctypes.c_char_p

    capacity = zstd.ZSTD_compressBound(len(data))
    destination = ctypes.create_string_buffer(capacity)
    source = ctypes.create_string_buffer(data, len(data))
    result = zstd.ZSTD_compress(destination, capacity, source, len(data), zstd.ZSTD_maxCLevel())
    if zstd.ZSTD_isError(result):
        fail("ZSTD_compress failed: " + zstd.ZSTD_getErrorName(result).decode("utf-8", "replace"))
    return destination.raw[:result]


def main() -> int:
    if len(sys.argv) != 6:
        fail(f"Usage: {sys.argv[0]} [input] [array] [none|zstd] [output.c] [output.h]")
    input_path, array_name, compression, output_c, output_h = sys.argv[1:]
    source = pathlib.Path(input_path).read_bytes()
    if not source:
        fail(f"Input file is empty or missing: {input_path}")

    compression = compression.lower()
    if compression == "zstd":
        output = zstd_compress(source)
    elif compression == "none":
        output = source
    else:
        fail(f"Unknown compression type: {compression}")

    for output_path in (output_c, output_h):
        pathlib.Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    with pathlib.Path(output_c).open("w", encoding="utf-8") as file:
        file.write(f"extern unsigned char {array_name}[{len(output)}];\n")
        file.write(f"unsigned char {array_name}[{len(output)}] = {{")
        for i, value in enumerate(output):
            if i % 16 == 0:
                file.write("\n    ")
            file.write(str(value))
            if i + 1 != len(output):
                file.write(", ")
        file.write("\n};\n")
        if compression == "zstd":
            file.write(f"extern unsigned long long {array_name}_uncompressed_size;\n")
            file.write(f"unsigned long long {array_name}_uncompressed_size = {len(source)};\n")

    with pathlib.Path(output_h).open("w", encoding="utf-8") as file:
        file.write("#ifdef __cplusplus\nextern \"C\" {\n#endif\n")
        file.write(f"extern unsigned char {array_name}[{len(output)}];\n")
        if compression == "zstd":
            file.write(f"extern unsigned long long {array_name}_uncompressed_size;\n")
        file.write("#ifdef __cplusplus\n}\n#endif\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
