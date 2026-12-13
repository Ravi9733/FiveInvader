#!/usr/bin/env python3
"""Use vcpkg's Android-built FFmpeg instead of the Linux prebuilt archive."""
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "thirdparty" / "ffmpeg-core" / "CMakeLists.txt"
if not path.is_file():
    raise SystemExit(f"ffmpeg-core checkout is missing: {path}")

text = path.read_text()
anchor = 'target_include_directories(${FFMPEG_CORE_NAME} INTERFACE "${CMAKE_CURRENT_SOURCE_DIR}/include")'
patch = '''target_include_directories(${FFMPEG_CORE_NAME} INTERFACE "${CMAKE_CURRENT_SOURCE_DIR}/include")

if (ANDROID)
    # The upstream prebuilt archive is a glibc Linux build, not an Android
    # NDK library. Use the arm64-android FFmpeg package from vcpkg instead.
    find_package(FFMPEG REQUIRED)
    target_include_directories(${FFMPEG_CORE_NAME} INTERFACE ${FFMPEG_INCLUDE_DIRS})
    target_link_directories(${FFMPEG_CORE_NAME} INTERFACE ${FFMPEG_LIBRARY_DIRS})
    target_link_libraries(${FFMPEG_CORE_NAME} INTERFACE ${FFMPEG_LIBRARIES})
    return()
endif()
'''

if patch in text:
    raise SystemExit(0)
if anchor not in text:
    raise SystemExit("Unrecognized ffmpeg-core CMake file; refusing to patch an unknown version.")

path.write_text(text.replace(anchor, patch, 1))
print("Patched ffmpeg-core to use Android/vcpkg FFmpeg libraries.")
