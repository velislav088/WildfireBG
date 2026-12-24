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
    WILDFIRE_REPO_CONFIG_03="${PROJECT_SOURCE_DIR}/../config/spread_model-0.3.yaml"
    WILDFIRE_REPO_CONFIG_04="${PROJECT_SOURCE_DIR}/../config/spread_model.yaml"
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
    # Bulgaria landscape pipeline (T-008): no network; rasterio-only tests skip themselves.
    add_test(NAME bulgaria_landscape_pipeline
        COMMAND ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/../scripts/data/test_make_bulgaria_landscape.py)
    set_tests_properties(bulgaria_landscape_pipeline PROPERTIES SKIP_RETURN_CODE 77)
    # Observed perimeter rasterisation (T-011a): skips itself without numpy and rasterio.
    add_test(NAME perimeter_rasterization
        COMMAND ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/../scripts/data/test_rasterize_perimeter.py)
    set_tests_properties(perimeter_rasterization PROPERTIES SKIP_RETURN_CODE 77)
    # Comparison with the observed burned area (T-011b): skips itself without numpy and rasterio.
    add_test(NAME burned_area_comparison
        COMMAND ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/../scripts/data/test_compare_burned_area.py)
    set_tests_properties(burned_area_comparison PROPERTIES SKIP_RETURN_CODE 77)
    # Plausibility check (T-040): pure functions only, skips itself without numpy and PyYAML.
    add_test(NAME plausibility_check
        COMMAND ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/../scripts/data/test_plausibility.py)
    set_tests_properties(plausibility_check PROPERTIES SKIP_RETURN_CODE 77)
    # Approximate time scale (T-060, ADR-0023): standard library only.
    add_test(NAME time_scale
        COMMAND ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/../scripts/data/test_time_scale.py)
    set_tests_properties(time_scale PROPERTIES SKIP_RETURN_CODE 77)
    # Published spread rates for the calibration (ADR-0029, A1): standard library only.
    add_test(NAME fire_targets
        COMMAND ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/../scripts/data/test_fire_targets.py)
    set_tests_properties(fire_targets PROPERTIES SKIP_RETURN_CODE 77)
    # Calibration fit and pass rules (ADR-0029, A1): skips itself without numpy and PyYAML.
    add_test(NAME calibration_fit
        COMMAND ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/../scripts/data/test_calibrate_spread.py)
    set_tests_properties(calibration_fit PROPERTIES SKIP_RETURN_CODE 77)
    # Fitted reconstruction of Kresna 2017 and the scar export (T-072): no engine, no network.
    add_test(NAME kresna_fit
        COMMAND ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/../scripts/data/test_fit_kresna.py)
    set_tests_properties(kresna_fit PROPERTIES SKIP_RETURN_CODE 77)
    add_test(NAME kresna_scar_export
        COMMAND ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/../scripts/data/test_export_kresna_scar.py)
    set_tests_properties(kresna_scar_export PROPERTIES SKIP_RETURN_CODE 77)
    add_test(NAME kresna_perimeter_dnbr
        COMMAND ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/../scripts/data/test_make_kresna_perimeter.py)
    set_tests_properties(kresna_perimeter_dnbr PROPERTIES SKIP_RETURN_CODE 77)
    # Kresna back-test v2 inputs (A2, ADR-0029): no network, no engine.
    foreach(_backtest_test fetch_firms fetch_overpasses fetch_era5_wind compare_fuel_epochs backtest_v2_inputs backtest_v2 backtest_v2_diagnostics)
        add_test(NAME backtest_v2_${_backtest_test}
            COMMAND ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/../scripts/data/test_${_backtest_test}.py)
        set_tests_properties(backtest_v2_${_backtest_test} PROPERTIES SKIP_RETURN_CODE 77)
    endforeach()
endif()

# CUDA engine tests (T-005), label `gpu`. Built only with WILDFIRE_ENABLE_CUDA=ON. Each test
# skips itself when no CUDA device is present.
if(WILDFIRE_ENABLE_CUDA)
    add_executable(wildfire_gpu_tests support/test_landscape.cpp gpu/test_cuda_engine.cpp)
    target_include_directories(wildfire_gpu_tests PRIVATE support)
    wildfire_strict_flags(wildfire_gpu_tests)
    target_link_libraries(wildfire_gpu_tests PRIVATE wildfire_core GTest::gtest_main)
    set(WILDFIRE_SYNTHETIC_01_DIR "${CMAKE_CURRENT_BINARY_DIR}/synthetic-01")
    target_compile_definitions(wildfire_gpu_tests PRIVATE
        WILDFIRE_REPO_CONFIG_03="${PROJECT_SOURCE_DIR}/../config/spread_model-0.3.yaml"
        WILDFIRE_REPO_CONFIG_04="${PROJECT_SOURCE_DIR}/../config/spread_model.yaml"
        WILDFIRE_FIXTURES_DIR="${CMAKE_CURRENT_SOURCE_DIR}/fixtures"
        WILDFIRE_SYNTHETIC_01_DIR="${WILDFIRE_SYNTHETIC_01_DIR}"
        WILDFIRE_KRESNA_DIR="${PROJECT_SOURCE_DIR}/../data/landscapes/kresna")

    # The 512x512 synthetic landscape (T-004) is regenerated into the build tree for the
    # equivalence test. Needs Python 3 with numpy.
    find_package(Python3 REQUIRED COMPONENTS Interpreter)
    add_test(NAME gpu_generate_synthetic_01
        COMMAND ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/../scripts/data/make_synthetic_landscape.py
                --seed 7 --size 512 --out ${WILDFIRE_SYNTHETIC_01_DIR})
    set_tests_properties(gpu_generate_synthetic_01 PROPERTIES LABELS gpu FIXTURES_SETUP synthetic_01)

    gtest_discover_tests(wildfire_gpu_tests DISCOVERY_TIMEOUT 60
        PROPERTIES LABELS gpu FIXTURES_REQUIRED synthetic_01 TIMEOUT 1800)

    # A CUDA build on a machine where no device is visible must fail cleanly with exit 5.
    set(_no_device_out ${CMAKE_CURRENT_BINARY_DIR}/no-device-out)
    add_test(NAME gpu_no_device_out_setup COMMAND ${CMAKE_COMMAND} -E make_directory ${_no_device_out})
    add_test(NAME gpu_no_device_out_cleanup COMMAND ${CMAKE_COMMAND} -E rm -rf ${_no_device_out})
    set_tests_properties(gpu_no_device_out_setup PROPERTIES LABELS gpu FIXTURES_SETUP no_device_out)
    set_tests_properties(gpu_no_device_out_cleanup PROPERTIES LABELS gpu FIXTURES_CLEANUP no_device_out)
    add_test(NAME gpu_no_visible_device_is_exit_5
        COMMAND wildfire-sim run --config ${PROJECT_SOURCE_DIR}/../config/spread_model.yaml
                --request ${CMAKE_CURRENT_SOURCE_DIR}/fixtures/request_small.json
                --landscape ${CMAKE_CURRENT_SOURCE_DIR}/fixtures/landscape_small
                --out ${_no_device_out} --device cuda)
    set_tests_properties(gpu_no_visible_device_is_exit_5 PROPERTIES
        LABELS gpu
        FIXTURES_REQUIRED no_device_out
        ENVIRONMENT "CUDA_VISIBLE_DEVICES=-1"
        PASS_REGULAR_EXPRESSION "\"exit_code\":5,\"error\":\"engine_error\"")
endif()
