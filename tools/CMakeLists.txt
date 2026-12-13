# Build host-side recompilers separately from Android targets.
#
# XenonRecomp must run during the build to generate the PPC C++ translation.
# When the parent project is cross-compiled with the Android NDK, compiling
# XenonRecomp with that toolchain would produce an Android executable that
# cannot run on the build host. Build it as a native host tool instead.

if (ANDROID)
    include(ExternalProject)

    set(FIVEINVADER_HOST_XENON_SOURCE "${CMAKE_CURRENT_SOURCE_DIR}/XenonRecomp")
    set(FIVEINVADER_HOST_XENON_BUILD "${CMAKE_BINARY_DIR}/host-tools/XenonRecomp")
    set(FIVEINVADER_HOST_XENON_EXE "${FIVEINVADER_HOST_XENON_BUILD}/XenonRecomp/XenonRecomp${CMAKE_EXECUTABLE_SUFFIX}")

    if (NOT EXISTS "${FIVEINVADER_HOST_XENON_SOURCE}/CMakeLists.txt")
        message(FATAL_ERROR "XenonRecomp submodule is missing. Run git submodule update --init --recursive.")
    endif()

    find_program(FIVEINVADER_HOST_CXX NAMES clang++ g++ REQUIRED)
    find_program(FIVEINVADER_HOST_CC NAMES clang gcc REQUIRED)

    set(_xenon_host_flags
        "-DXENON_RECOMP_CONFIG_FILE_PATH=\\\"${CMAKE_SOURCE_DIR}/FiveInvaderLib/config/GTA5.toml\\\" -DXENON_RECOMP_HEADER_FILE_PATH=\\\"${FIVEINVADER_HOST_XENON_SOURCE}/XenonUtils/ppc_context.h\\\"")

    # Add the subproject to this build so XenonUtils and its dependencies are
    # compiled for Android. Its XenonRecomp executable is deliberately excluded
    # from the default build; the host executable is built separately below.
    add_subdirectory("${FIVEINVADER_HOST_XENON_SOURCE}" "${CMAKE_BINARY_DIR}/android-tools/XenonRecomp" EXCLUDE_FROM_ALL)

    # XenosRecomp's subproject supplies zstd and the host DXC tool used to
    # compile HLSL into SPIR-V. The recompiler executable itself stays excluded.
    add_subdirectory("${CMAKE_CURRENT_SOURCE_DIR}/XenosRecomp" "${CMAKE_BINARY_DIR}/android-tools/XenosRecomp" EXCLUDE_FROM_ALL)
    set(DIRECTX_DXC_TOOL "python3;${CMAKE_SOURCE_DIR}/tools/run_dxc.py" CACHE STRING "Host DXC launcher" FORCE)

    ExternalProject_Add(FiveInvaderHostXenonRecomp
        SOURCE_DIR "${FIVEINVADER_HOST_XENON_SOURCE}"
        BINARY_DIR "${FIVEINVADER_HOST_XENON_BUILD}"
        CMAKE_ARGS
            "-DCMAKE_BUILD_TYPE=Release"
            "-DCMAKE_C_COMPILER=${FIVEINVADER_HOST_CC}"
            "-DCMAKE_CXX_COMPILER=${FIVEINVADER_HOST_CXX}"
            "-DCMAKE_CXX_FLAGS=${_xenon_host_flags}"
        BUILD_COMMAND "${CMAKE_COMMAND}" --build <BINARY_DIR> --target XenonRecomp --config Release
        INSTALL_COMMAND ""
        BUILD_BYPRODUCTS "${FIVEINVADER_HOST_XENON_EXE}"
        USES_TERMINAL_CONFIGURE TRUE
        USES_TERMINAL_BUILD TRUE
    )

    add_executable(XenonRecompHost IMPORTED GLOBAL)
    set_target_properties(XenonRecompHost PROPERTIES IMPORTED_LOCATION "${FIVEINVADER_HOST_XENON_EXE}")
    add_dependencies(XenonRecompHost FiveInvaderHostXenonRecomp)
else()
    add_subdirectory("${CMAKE_CURRENT_SOURCE_DIR}/XenonRecomp")
    add_subdirectory("${CMAKE_CURRENT_SOURCE_DIR}/XenosRecomp")
    add_subdirectory("${CMAKE_CURRENT_SOURCE_DIR}/file_to_c")
endif()
