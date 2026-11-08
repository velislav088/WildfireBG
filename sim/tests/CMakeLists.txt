# SPDX-License-Identifier: GPL-3.0-or-later

FetchContent_Declare(googletest
    URL https://github.com/google/googletest/archive/refs/tags/v1.15.2.tar.gz
    DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
set(gtest_force_shared_crt ON CACHE BOOL "" FORCE)
set(INSTALL_GTEST OFF CACHE BOOL "" FORCE)
set(BUILD_GMOCK OFF CACHE BOOL "" FORCE)
FetchContent_MakeAvailable(googletest)
include(GoogleTest)

add_executable(wildfire_tests
    support/test_landscape.cpp
    test_model.cpp
    test_io.cpp
    test_inputs.cpp
    test_engine.cpp
    test_cli.cpp
    test_fixture_landscape.cpp
    determinism/test_determinism.cpp)
target_include_directories(wildfire_tests PRIVATE support)
wildfire_strict_flags(wildfire_tests)
target_link_libraries(wildfire_tests PRIVATE wildfire_core GTest::gtest_main)
target_compile_definitions(wildfire_tests PRIVATE
    WILDFIRE_REPO_CONFIG="${PROJECT_SOURCE_DIR}/../config/spread_model.yaml"
    WILDFIRE_FIXTURES_DIR="${CMAKE_CURRENT_SOURCE_DIR}/fixtures")
gtest_discover_tests(wildfire_tests DISCOVERY_TIMEOUT 60)

# Process-level checks on the real binary: exit codes reach the OS unchanged.
add_test(NAME cli_process_version COMMAND wildfire-sim --version)
add_test(NAME cli_process_bad_usage COMMAND wildfire-sim run --config)
set_tests_properties(cli_process_bad_usage PROPERTIES WILL_FAIL TRUE)

# Synthetic landscape generator (T-004): determinism and committed-fixture check.
# Needs Python 3 with numpy; reported as skipped (exit 77) when numpy is missing.
find_package(Python3 COMPONENTS Interpreter)
if(Python3_Interpreter_FOUND)
    add_test(NAME synthetic_landscape_generator
        COMMAND ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/../scripts/data/test_make_synthetic_landscape.py)
    set_tests_properties(synthetic_landscape_generator PROPERTIES SKIP_RETURN_CODE 77)
endif()
