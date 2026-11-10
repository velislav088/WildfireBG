# Checkpoint: 2026-11-10, codex, T-051 arrival implementation

- **Agent:** codex
- **Sprint:** 1
- **Branch:** `feat/T-051-arrival-time-output`
- **PR:** #120 (draft; awaiting GPU validation); contract PR #115 merged

## Done this session

- Implemented the maintainer-approved ADR-0021 in the engine lane under the explicit targeted
  takeover authorization. API and web were not changed.
- CPU records each deduplicated ignition into uint64 per-cell sums. CUDA stores a uint32 first
  step only on its successful atomic claim, then reduces to uint64 aggregate sums. Initial
  ignition contributes 0. CUDA batch sizing includes the new memory.
- Shared conversion computes a conditional mean with double division then float32, or -1 for
  no burns. The CLI always writes `arrival_time_mean.tif` and adds the two output names to
  the schema_version 1 manifest. Arrival-only GDAL_NODATA is -1; default probability encoding
  remains unchanged.
- Added hand-computed deterministic timing/cutoff/duplicate-parent coverage, stochastic two-cell
  conditional mean (arrivals 1, absent, 2, 2; sum 5 / count 3), wide-sum conversion, never-burned
  and burnout cases, CLI metadata/error mapping, recorded old probability checksum, and arrival
  byte determinism. GPU tests cover exact first-claim timing, deterministic bytes, batching, and
  scenario tolerance with compared/excluded/never-burned counts and non-vacuous spread coverage.
- T-052 fixture: `sim/tests/fixtures/arrival_time_mean_small.tif` (16,682 bytes), generated from
  `request_small.json`, repository config and `landscape_small`; exact commands and input hashes
  are in the fixture README. It is 64 x 64 float32, EPSG:32635, 30 m pixels, ignition 0 and
  354 no-data (-1) cells. External rasterio inspection confirmed type, CRS, transform and noData.
  SHA256: `079f5721815e4dc128310dad437dbf85403c9c4819e8503975debbec1c71e524`.

## Decisions and contracts

ADR-0021 was already accepted by the maintainer and merged through #115. No further decision,
contract text, request schema, model configuration, API or web changes.

## Tests and checks

Commands below run from the repository root. Windows builds first call
`C:/Program Files/Microsoft Visual Studio/18/Community/Common7/Tools/VsDevCmd.bat -arch=x64`
in `cmd /c`. The local Python with data dependencies is
`C:/Users/Gigabyte/Projects/WildfireBG/api/.venv/Scripts/python.exe` (numpy 2.5.4, rasterio 1.5.2).

- Before production edits: `cmake -S sim -B sim/build-arrival-before -G Ninja
  -DCMAKE_BUILD_TYPE=Release`, `cmake --build sim/build-arrival-before --parallel 8`,
  `ctest --test-dir sim/build-arrival-before --output-on-failure`: 63 tests, 59 passed and four
  data-pipeline tests skipped because the default Python lacked numpy/rasterio. The old binaries
  were retained without rebuilding their engine from changed source.
- New arrival tests initially failed to compile because the arrival interface did not exist.
  The metadata test then failed at runtime with empty nodata versus expected -1 before the
  GDAL_NODATA reader/writer and arrival-only tag were added.
- New CPU Release build: `cmake -S sim -B sim/build-arrival-after -G Ninja
  -DCMAKE_BUILD_TYPE=Release -DPython3_EXECUTABLE=<Python above>`, then
  `cmake --build sim/build-arrival-after --parallel 8` and
  `ctest --test-dir sim/build-arrival-after --output-on-failure`: 69/69 passed, no skips, 5.21 s.
- `python sim/tests/compare_probability_baseline.py --old-engine
  sim/build-arrival-before/wildfire-sim.exe --new-engine
  sim/build-arrival-after/wildfire-sim.exe --device cpu`: identical true; both probability hashes
  `265682ee80e17653fa44da5f93b5e034fb1b847970c2a87adb04da96fb33ebf9`. Old source revision
  `7ece3efbb9d972b700efd7e9b6c2b2bc70fe2a97`, prior to the engine edits.
- `cmake -S sim -B sim/build-arrival-cuda -G Ninja -DCMAKE_BUILD_TYPE=Release
  -DWILDFIRE_ENABLE_CUDA=ON -DPython3_EXECUTABLE=<Python above>` and
  `cmake --build sim/build-arrival-cuda --parallel 8`: passed with nvcc 13.5.37,
  MSVC 19.51.36260.0, `sm_75` and `sm_120`, `--fmad=false`.
- The builds reused pinned FetchContent source directories from `sim/build-arrival-before/_deps`
  with `FETCHCONTENT_SOURCE_DIR_NLOHMANN_JSON`, `FETCHCONTENT_SOURCE_DIR_YAML_CPP` and
  `FETCHCONTENT_SOURCE_DIR_GOOGLETEST`; fresh builds may download the same pinned dependencies.
- clang-format (Google style, indent 4, column limit 110) and `git diff --check`: passed.
- CPU full-pipeline benchmark: Ryzen 7 260 laptop, Windows 11, MSVC Release, unchanged model,
  512 x 512 / 30 m, 500 members, 400 steps, seed 42, centre ignition, toward 225 degrees,
  medians of five. Before/after: generated wind 6: 8.64661/8.25610 s; generated wind 0:
  6.07174/6.11855 s; synthetic-01 wind 6: 9.48564/9.41894 s; synthetic-01 wind 0:
  4.03246/4.14756 s. All final row pairs ran serially, no overlapping builds/benchmarks.
  Earlier overlapping samples were discarded. Timing noise prevents claiming a performance
  improvement. Reproduction and measured values are in `docs/model/benchmarks.md`.

## Blockers and remaining hardware gates

Independent source and final handoff review found no blocking issues. The fixture was
explicitly force-added despite the TIFF ignore rule and is tracked. The parent independently
reran all 69 CPU tests (no skips) and the old/new CPU byte comparison before publishing #120.

The maintainer explicitly allowed GPU validation to wait. No GPU device or runner changes were
attempted. CUDA compilation is not GPU execution evidence. WIL-89 remains In Progress and this
implementation must stay unmerged until the hardware gates are satisfied:

1. Build the old pre-arrival revision separately with CUDA. On visible hardware run
   `python sim/tests/compare_probability_baseline.py --old-engine <old>/wildfire-sim.exe
   --new-engine <new>/wildfire-sim.exe --device cuda` to capture and compare same-device old/new
   probability bytes. Do not substitute a CPU checksum for an old CUDA capture.
2. Run `ctest --test-dir <new-cuda-build> -L gpu --output-on-failure --no-tests=error` with real
   coverage (not skipped). Supply numpy for synthetic-01 and the Kresna tile for that scenario.
   Investigate any arrival mismatch; never exclude it or loosen ADR tolerance.
3. Run `python sim/bench/run_benchmarks.py --build <new-cuda-build>` and the matching old CUDA
   benchmark, preserving four before/after rows and hardware details. Remeasure largest-grid
   batching with arrivals. Historical T-010 CUDA timings do not validate the new feature.

## Proposals outside scope

None.

## Next three actions

1. [codex] Finish independent review, open the implementation PR, and retain In Progress.
2. [maintainer/codex] When the GPU is available, run the remaining baseline, CTest and benchmark
   gates; require green CI before an engine merge.
3. [codex] Hand the fixture and ADR-0021 semantics to T-052; keep API/web in their separate tasks.
