# T-001: Build the CPU reference engine

- **Status:** Done (PR #18)
- **Owner:** agent:claude
- **Sprint:** 0
- **Depends on:** none
- **GitHub issue:** see Project board, T-001
- **Related ADRs:** ADR-0004, ADR-0008; proposes ADR-0012 (raster I/O library)
- **Branch:** `feat/T-001-cpu-reference-engine`

## Goal

Implement the CPU reference engine as a CLI that follows `docs/engine-interface.md` exactly,
and implements the model in `docs/model/spread-model.md` with parameters from
`config/spread_model.yaml`. This is the ground truth for the CUDA engine (ADR-0008) and the
first working output of the project.

## Scope

**In scope**

- `sim/` only: CMake project, `wildfire-sim` executable, model header, RNG and seed derivation,
  request and config parsing with validation, landscape loading with checksum verification,
  ensemble runner, output writers, manifest writer, unit and determinism tests.
- `sim/tests/fixtures/` for small test landscapes (generated, not downloaded).
- `sim/README.md` with build and run instructions.

**Out of scope**

- CUDA code (T-005, Sprint 1). Do not add CUDA sources in this task.
- Any API or web code.
- Changing `docs/engine-interface.md` or `docs/model/spread-model.md`. If you find a gap, propose
  the change in the PR and in the checkpoint; the maintainer decides.
- Real data download. Use synthetic landscapes from T-004.

## Acceptance criteria

- [x] `cmake -S sim -B sim/build && cmake --build sim/build` succeeds on Windows (MSVC 2026) and Linux (GCC 13+ or Clang 17+).
- [x] `wildfire-sim run` implements the exit codes in `docs/engine-interface.md` (0, 2, 3, 4, 5), each with a test.
- [x] Request validation rejects unknown fields and out-of-range values exactly as documented.
- [x] Ensemble member `k` uses `derive_seed(S, k)`. The derivation function is documented in the header and has a unit test with fixed expected values.
- [x] Spread follows `docs/model/spread-model.md` step by step, including the fixed neighbour order and the end-of-step ignition rule. Tests cover: wind factor at 0, 90 and 180 degrees, slope factor sign, non-burnable target never ignites, clamp at `max_ignition_probability`.
- [x] Determinism test: two runs with the same inputs and seed produce byte-identical `burn_probability.tif` (or identical raw buffers, if the writer is deferred).
- [x] `run_manifest.json` contains every field in `docs/engine-interface.md`.
- [x] Performance measured and recorded: a 512×512 synthetic landscape, 500 members, median of 5 runs, on the maintainer's laptop. Result goes in the PR and in `sim/README.md`. Target: under 60 seconds. If it misses, the PR says so with the measurement; do not optimize silently.
- [x] All engine tests pass in CTest.

## How to test

```
cmake -S sim -B sim/build -DCMAKE_BUILD_TYPE=Release
cmake --build sim/build --parallel
ctest --test-dir sim/build --output-on-failure
./sim/build/wildfire-sim run --config config/spread_model.yaml --request sim/tests/fixtures/request_small.json --landscape sim/tests/fixtures/landscape_small --out /tmp/out-small
```

## Notes for the agent

- **Raster I/O decision first.** `docs/engine-interface.md` requires GeoTIFF for inputs and output.
  Before writing I/O code, open ADR-0012 comparing GDAL (C++ API, Windows install via vcpkg or
  conda) with a minimal GeoTIFF reader and writer for single-band float32 and uint8 with a fixed
  geotransform. Recommend one. Do not choose silently. Implement only after the maintainer accepts
  the ADR (it may be accepted in the same PR review; ask in the checkpoint if no answer arrives).
- Keep the model in one header (`sim/include/wildfire/model.hpp`) so the CUDA path can reuse it later.
- Use integer row/column indexing, row-major storage, and no hidden global state.
- Use `std::mt19937_64` or a documented splitmix64-based generator. Document the choice in the ADR or the header.
- Do not use wall-clock time for results. `started_at` in the manifest is metadata only.
- Floating-point: use `double` for the model; document that the CPU path is deterministic on the same compiler and platform.
