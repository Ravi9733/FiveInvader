project("FiveInvaderLib")

add_compile_options(
    -fno-strict-aliasing
)

if (WIN32)
    add_compile_options(/fp:strict)
else()
    add_compile_options(-ffp-model=strict)
endif()

if (NOT ANDROID)
    target_compile_definitions(XenonRecomp PRIVATE
        XENON_RECOMP_CONFIG_FILE_PATH=\"${CMAKE_CURRENT_SOURCE_DIR}/config/GTA5.toml\"
        XENON_RECOMP_HEADER_FILE_PATH=\"${FIVEINVADER_TOOLS_ROOT}/XenonRecomp/XenonUtils/ppc_context.h\")
endif()

set(FIVEINVADER_PPC_RECOMPILED_SOURCES
    "${CMAKE_CURRENT_SOURCE_DIR}/ppc/ppc_config.h"
    "${CMAKE_CURRENT_SOURCE_DIR}/ppc/ppc_context.h"
    "${CMAKE_CURRENT_SOURCE_DIR}/ppc/ppc_func_mapping.cpp"
    "${CMAKE_CURRENT_SOURCE_DIR}/ppc/ppc_recomp_shared.h"
)

# XenonRecomp emits one ppc_recomp.N.cpp file per 256 functions.
# GTA V patch scripts are tied to this exact 374-chunk translation layout;
# validate the generated count and required patch targets before compiling.
foreach(i RANGE 0 373)
    list(APPEND FIVEINVADER_PPC_RECOMPILED_SOURCES "${CMAKE_CURRENT_SOURCE_DIR}/ppc/ppc_recomp.${i}.cpp")
endforeach()

if (ANDROID)
    set(FIVEINVADER_XENON_RECOMP_TARGET XenonRecompHost)
else()
    set(FIVEINVADER_XENON_RECOMP_TARGET XenonRecomp)
endif()

add_custom_command(
    OUTPUT
        ${FIVEINVADER_PPC_RECOMPILED_SOURCES}
    COMMAND
        $<TARGET_FILE:${FIVEINVADER_XENON_RECOMP_TARGET}> "${CMAKE_CURRENT_SOURCE_DIR}/config/GTA5.toml" "${FIVEINVADER_TOOLS_ROOT}/XenonRecomp/XenonUtils/ppc_context.h"
    COMMAND
        python3 "${CMAKE_CURRENT_SOURCE_DIR}/../tools/patch_ppc_case_blocks.py" "${CMAKE_CURRENT_SOURCE_DIR}/ppc"
    COMMAND
        python3 "${CMAKE_CURRENT_SOURCE_DIR}/../tools/patch_ppc_xml_switch.py" "${CMAKE_CURRENT_SOURCE_DIR}/ppc"
    COMMAND
        python3 "${CMAKE_CURRENT_SOURCE_DIR}/../tools/patch_ppc_allocator_guards.py"
    COMMAND
        python3 "${CMAKE_CURRENT_SOURCE_DIR}/../tools/validate_gta5_ppc_generation.py" --ppc-dir "${CMAKE_CURRENT_SOURCE_DIR}/ppc"
    DEPENDS
        "${CMAKE_CURRENT_SOURCE_DIR}/../tools/patch_ppc_case_blocks.py"
        "${CMAKE_CURRENT_SOURCE_DIR}/../tools/patch_ppc_xml_switch.py"
        "${CMAKE_CURRENT_SOURCE_DIR}/../tools/patch_ppc_allocator_guards.py"
        "${CMAKE_CURRENT_SOURCE_DIR}/../tools/validate_gta5_ppc_generation.py"
        ${FIVEINVADER_XENON_RECOMP_TARGET}
        "${CMAKE_CURRENT_SOURCE_DIR}/private/default.xex"
        "${CMAKE_CURRENT_SOURCE_DIR}/config/GTA5.toml"
        "${CMAKE_CURRENT_SOURCE_DIR}/config/GTA5_switch_tables.toml"
        "${FIVEINVADER_TOOLS_ROOT}/XenonRecomp/XenonUtils/ppc_context.h"
    USES_TERMINAL
)

# NOTE: GTA V shader handling is different from Sonic '06
# The shader.arc/shader_lt.arc extraction is disabled for GTA V
# A stub shader_cache.cpp is used until GTA V shader extraction is implemented
#
# Original Sonic '06 shader extraction (disabled):
# add_custom_command(
#     OUTPUT
#         "${CMAKE_CURRENT_SOURCE_DIR}/private/shader"
#     COMMAND
#         $<TARGET_FILE:u8extract> "${CMAKE_CURRENT_SOURCE_DIR}/private/shader.arc" "${CMAKE_CURRENT_SOURCE_DIR}/private/shader"
#     COMMAND
#         $<TARGET_FILE:u8extract> "${CMAKE_CURRENT_SOURCE_DIR}/private/shader_lt.arc" "${CMAKE_CURRENT_SOURCE_DIR}/private/shader"
#     DEPENDS
#         "${CMAKE_CURRENT_SOURCE_DIR}/private/shader.arc"
#         "${CMAKE_CURRENT_SOURCE_DIR}/private/shader_lt.arc"
# )

set(XENOS_RECOMP_ROOT "${FIVEINVADER_TOOLS_ROOT}/XenosRecomp/XenosRecomp")
set(XENOS_RECOMP_INCLUDE "${XENOS_RECOMP_ROOT}/shader_common.h")

if (TARGET XenosRecomp)
    target_compile_definitions(XenosRecomp PRIVATE
        XENOS_RECOMP_INPUT=\"${CMAKE_CURRENT_SOURCE_DIR}/private/shader\"
        XENOS_RECOMP_OUTPUT=\"${CMAKE_CURRENT_SOURCE_DIR}/shader/shader_cache.cpp\"
        XENOS_RECOMP_INCLUDE_INPUT=\"${XENOS_RECOMP_INCLUDE}\"
        FIVEINVADER
    )
endif()

file(GLOB XENOS_RECOMP_SOURCES 
    "${XENOS_RECOMP_ROOT}/*.h"
    "${XENOS_RECOMP_ROOT}/*.cpp"
)

# NOTE: Shader recompilation disabled for GTA V
# Using stub shader_cache.cpp until GTA V shader extraction is implemented
#
# add_custom_command(
#     OUTPUT 
#         "${CMAKE_CURRENT_SOURCE_DIR}/shader/shader_cache.cpp"
#     COMMAND
#         $<TARGET_FILE:XenosRecomp>
#     DEPENDS 
#         "${CMAKE_CURRENT_SOURCE_DIR}/private/shader"
#         ${XENOS_RECOMP_SOURCES}
#         ${XENOS_RECOMP_INCLUDE}
#     USES_TERMINAL
# )

set_source_files_properties(
    "${CMAKE_CURRENT_SOURCE_DIR}/ppc/ppc_indirect.cpp"
    PROPERTIES GENERATED TRUE
)

add_library(FiveInvaderLib
    ${FIVEINVADER_PPC_RECOMPILED_SOURCES}
    "ppc/ppc_indirect.cpp"
    "shader/shader_cache.h"
    "shader/shader_cache.cpp"
)

if (ANDROID)
    add_dependencies(FiveInvaderLib FiveInvaderHostXenonRecomp)
endif()

target_include_directories(FiveInvaderLib PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
target_include_directories(FiveInvaderLib PRIVATE "${FIVEINVADER_TOOLS_ROOT}/XenonRecomp/thirdparty/simde")
target_precompile_headers(FiveInvaderLib PUBLIC "ppc/ppc_recomp_shared.h")
