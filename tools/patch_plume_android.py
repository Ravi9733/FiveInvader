#!/usr/bin/env python3
"""Patch the checked-out Plume CMake platform gate for Android Vulkan builds."""
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "thirdparty" / "plume" / "CMakeLists.txt"
if not path.is_file():
    raise SystemExit(f"Plume checkout is missing: {path}")

text = path.read_text()
old = 'string(COMPARE EQUAL ${CMAKE_SYSTEM_NAME} "Linux" IS_LINUX)'
new = '''if(CMAKE_SYSTEM_NAME STREQUAL "Linux" OR ANDROID)
    set(IS_LINUX TRUE)
else()
    set(IS_LINUX FALSE)
endif()'''

if new in text:
    raise SystemExit(0)
if old not in text:
    raise SystemExit("Unrecognized Plume CMake platform check; refusing to patch an unknown version.")

path.write_text(text.replace(old, new, 1))
print("Patched Plume to enable its SDL2 Vulkan backend on Android.")
