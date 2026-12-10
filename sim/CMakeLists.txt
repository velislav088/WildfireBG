# SPDX-License-Identifier: GPL-3.0-or-later
#
# WildfireBG simulation engine. CPU reference (T-001). CUDA comes in T-005.

cmake_minimum_required(VERSION 3.20)
project(wildfire_sim VERSION 0.3.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
    set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type" FORCE)
endif()

option(WILDFIRE_BUILD_TESTS "Build the engine tests" ON)
option(WILDFIRE_ENABLE_CUDA "Build the CUDA engine (needs the CUDA toolkit)" OFF)

if(WILDFIRE_ENABLE_CUDA)
    # RTX 5050 (sm_120) and GTX 1660 (sm_75) unless the caller sets CMAKE_CUDA_ARCHITECTURES.
    if(NOT DEFINED CMAKE_CUDA_ARCHITECTURES)
        set(CMAKE_CUDA_ARCHITECTURES "75;120")
    endif()
    enable_language(CUDA)
    set(CMAKE_CUDA_STANDARD 17)
    set(CMAKE_CUDA_STANDARD_REQUIRED ON)
    find_package(CUDAToolkit REQUIRED)
endif()

# Strict IEEE floating point: no -ffast-math, no FMA contraction. The CPU reference must be
# bit-reproducible on one compiler and platform (docs/model/spread-model.md).
# Applied to the project's own targets only (see wildfire_strict_flags below).
if(MSVC)
    set(WILDFIRE_CXX_FLAGS /W4 /permissive- /fp:precise /utf-8)
else()
    set(WILDFIRE_CXX_FLAGS -Wall -Wextra -Wpedantic -ffp-contract=off)
endif()
function(wildfire_strict_flags target)
    target_compile_options(${target} PRIVATE $<$<COMPILE_LANGUAGE:CXX>:${WILDFIRE_CXX_FLAGS}>)
endfunction()

# ---- Third-party dependencies, pinned by tag ------------------------------------------------
# nlohmann/json (MIT) for request and manifest JSON. yaml-cpp (MIT) for spread_model.yaml.
# GoogleTest (BSD-3-Clause) for tests. All GPL-3.0-compatible.
include(FetchContent)
set(FETCHCONTENT_QUIET ON)

FetchContent_Declare(nlohmann_json
    URL https://github.com/nlohmann/json/releases/download/v3.11.3/json.tar.xz
    URL_HASH SHA256=d6c65aca6b1ed68e7a182f4757257b107ae403032760ed6ef121c9d55e81757d
    DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
set(JSON_BuildTests OFF CACHE INTERNAL "")
set(JSON_Install OFF CACHE INTERNAL "")

FetchContent_Declare(yaml_cpp
    GIT_REPOSITORY https://github.com/jbeder/yaml-cpp.git
    GIT_TAG yaml-cpp-0.9.0  # 0.8.0 fails on current GCC (missing <cstdint>)
    GIT_SHALLOW TRUE)
set(YAML_CPP_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(YAML_CPP_BUILD_TOOLS OFF CACHE BOOL "" FORCE)
set(YAML_CPP_BUILD_CONTRIB OFF CACHE BOOL "" FORCE)
set(YAML_CPP_INSTALL OFF CACHE BOOL "" FORCE)
set(YAML_BUILD_SHARED_LIBS OFF CACHE BOOL "" FORCE)

FetchContent_MakeAvailable(nlohmann_json yaml_cpp)

# ---- Engine version and commit, recorded in run_manifest.json --------------------------------
find_package(Git QUIET)
set(WILDFIRE_ENGINE_COMMIT "unknown")
if(GIT_FOUND)
    execute_process(
        COMMAND ${GIT_EXECUTABLE} rev-parse --short=7 HEAD
        WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
        OUTPUT_VARIABLE _wildfire_commit
        OUTPUT_STRIP_TRAILING_WHITESPACE
        ERROR_QUIET
        RESULT_VARIABLE _wildfire_git_result)
    if(_wildfire_git_result EQUAL 0 AND _wildfire_commit)
        set(WILDFIRE_ENGINE_COMMIT "${_wildfire_commit}")
    endif()
endif()
configure_file(src/version.hpp.in ${CMAKE_CURRENT_BINARY_DIR}/generated/wildfire/version.hpp @ONLY)

# ---- Engine library (everything except main), shared by the CLI and the tests ---------------
add_library(wildfire_core STATIC
    src/cli.cpp
    src/config.cpp
    src/engine_cpu.cpp
    src/geotiff.cpp
    src/landscape.cpp
    src/request.cpp
    src/sha256.cpp)
target_include_directories(wildfire_core
    PUBLIC include
    PRIVATE ${CMAKE_CURRENT_BINARY_DIR}/generated)
target_link_libraries(wildfire_core PUBLIC nlohmann_json::nlohmann_json PRIVATE yaml-cpp::yaml-cpp)

wildfire_strict_flags(wildfire_core)

if(WILDFIRE_ENABLE_CUDA)
    # --fmad=false: no fused multiply-add, so device arithmetic rounds like the CPU's.
    # No --use_fast_math: exp() and division stay IEEE-accurate.
    target_sources(wildfire_core PRIVATE src/engine_cuda.cu)
    target_compile_options(wildfire_core PRIVATE $<$<COMPILE_LANGUAGE:CUDA>:--fmad=false>)
    if(MSVC)
        target_compile_options(wildfire_core PRIVATE $<$<COMPILE_LANGUAGE:CUDA>:-Xcompiler=/utf-8,/fp:precise>)
    else()
        target_compile_options(wildfire_core PRIVATE $<$<COMPILE_LANGUAGE:CUDA>:-Xcompiler=-ffp-contract=off>)
    endif()
    target_compile_definitions(wildfire_core PUBLIC WILDFIRE_HAVE_CUDA=1)
    target_link_libraries(wildfire_core PUBLIC CUDA::cudart_static)
else()
    target_sources(wildfire_core PRIVATE src/engine_cuda_stub.cpp)
endif()

add_executable(wildfire-sim src/main.cpp)
wildfire_strict_flags(wildfire-sim)
target_link_libraries(wildfire-sim PRIVATE wildfire_core)

# Benchmark helper (not part of CTest): times the CLI on a 512x512 synthetic landscape.
add_executable(wildfire-bench bench/bench_cpu.cpp tests/support/test_landscape.cpp)
target_include_directories(wildfire-bench PRIVATE tests/support)
target_link_libraries(wildfire-bench PRIVATE wildfire_core)
wildfire_strict_flags(wildfire-bench)

if(WILDFIRE_BUILD_TESTS)
    enable_testing()
    add_subdirectory(tests)
endif()
