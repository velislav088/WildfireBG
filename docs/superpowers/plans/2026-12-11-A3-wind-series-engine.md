# A3 part 1: wind that changes over time in the engine, implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The engine accepts `wind_series` in request schema 2 and applies it step by step, on CPU and CUDA alike.

**Architecture:** The request parser reads either `wind` or `wind_series`. The CLI checks the series against the run's length once the step is known, and fills the first step of each entry, as it does for horizons. The host builds one wind factor table per entry once (`precompute.hpp`). The CPU engine switches tables at entry boundaries. The CUDA engine uploads all tables once and copies the current one into constant memory at entry boundaries. A `wind` object is one table, so a one-entry series runs exactly the `wind` code path.

**Tech Stack:** C++17, CUDA, nlohmann/json, GoogleTest, CMake.

**Spec:** `docs/decisions/ADR-0029-real-time-and-wind-series.md`, items 4 (domain flag), 14 and 15, and "Compatibility and rollout" (request schema 2).

## Global Constraints

- **`wind` does not change.** Schema 1 and schema 2 requests with `wind` give byte-identical rasters to the base commit (`sim/tests/compare_probability_baseline.py`, the determinism tests).
- **Exit codes keep their meaning.** A malformed series is exit 2; no new exit code.
- **Out of scope:** the API (item 16), the map editor (item 17), the back-test (A2), config files.

## Decisions this plan fixes (the ADR leaves them open)

- **Shape (parser, exit 2):** `wind_series` is a JSON array of 1 to 168 objects with exactly the keys `from_min` (integer), `speed_ms` (number, 0 to 30) and `toward_deg` (number, 0 to 360). The first `from_min` is 0, and the values strictly increase. More than 168 entries is exit 2, like the other schema maxima (`max_steps` above 50,000, more than 6 horizons); exit 4 stays for operator caps.
- **Exactly one of `wind` and `wind_series`:** both, or neither, is exit 2. In a schema 1 request `wind_series` is an unknown field (exit 2).
- **Against the run (CLI, after the landscape loads, exit 2):** every `from_min × 60 < max_steps × time_step_s`. A relative margin of 1e-9 keeps an entry equal to the run's length rejected despite rounding, as the horizon check does the other way.
- **First step of an entry:** `first_step(from_min) = 1 + min { k ≥ 0 : k × time_step_s ≥ from_min × 60 }`, in double, corrected by ±1 so the inequality holds exactly. At step `t` the engine uses the last entry with `first_step ≤ t`. That is item 15's rule: the last entry with `from_min × 60 ≤ (t − 1) × time_step_s`.
- **Domain flag:** `outside_calibrated_domain` is `true` when any entry's speed is outside `calibrated_domain.wind_speed_ms` (or the cell size is outside, as today).

## Data structures

- `wildfire::WindEntry { int from_min; double speed_ms; double toward_deg; }` and `constexpr std::size_t kMaxWindEntries = 168;` in `request.hpp`.
- `Request::wind_series` (empty for a `wind` request) and `Request::wind_series_steps` (first step of each entry, filled by the CLI, like `horizon_steps`).
- `int wind_entry_first_step(int from_min, double time_step_s)` in `engine.hpp`, beside `horizon_step_limit`.
- `precompute.hpp`: `struct WindTable { double factor[256][kNeighbourCount]; }`; `Precomputed::wind` becomes `std::vector<WindTable>` (one per entry; one for `wind`) and `Precomputed::wind_first_step` (`{1}` for `wind`).
- CUDA: `c_wind` stays in constant memory. With more than one entry, a device buffer holds every table, uploaded once; at an entry boundary, and at the start of each batch, the current table is copied device to device into `c_wind`.

## Tests

- `test_inputs.cpp`
  - `Request.WindSeriesParses`: two entries; `wind_series` filled, echo unchanged.
  - `Request.WindSeriesShapeErrorsAreExitTwo`: empty, 169 entries, first `from_min` not 0, equal or decreasing `from_min`, float `from_min`, negative `from_min`, speed −0.1 and 30.01, direction 360.5, unknown key in an entry, missing key, not an array, an entry not an object.
  - `Request.WindAndWindSeriesAreExclusive`: both → 2, neither → 2, `wind_series` in schema 1 → 2; 168 entries parse.
- `test_engine.cpp`
  - `WindSeries.FirstStepOfAnEntry`: exact boundaries (an entry that starts on a step boundary, one inside a step, a step of 6.000000000000001 s, `from_min` 0 → step 1).
  - `WindSeries.ChangesDirectionAtTheEntryBoundary`: a 1 × N strip, ignition near the middle, wind that ignites only downwind; east first, then west. The first cell west of the ignition ignites exactly at the entry's first step, for an entry on a step boundary and for one inside a step.
  - `WindSeries.OneEntryMatchesWind`: same counts, arrival sums and horizon counts as the `wind` request on a hilly landscape.
  - `WindSeries.TwoEntriesDifferFromEither`: the series result differs from both constant winds (the switch does something).
- `test_cli.cpp`
  - `Cli.OneEntryWindSeriesGivesIdenticalRasters`: `burn_probability.tif`, `arrival_time_mean.tif` and a horizon raster byte-identical to the `wind` run; manifest echoes the series.
  - `Cli.WindSeriesPastTheRunIsExitTwo`: `from_min` equal to the run's length → 2, one minute less → 0.
  - `Cli.WindSeriesSetsTheDomainFlag`: all entries inside → `false`; one entry at 1 m/s → `true`.
- `gpu/test_cuda_engine.cpp`
  - `Cuda.OneEntryWindSeriesMatchesWindExactly`: counts, arrival sums, horizon counts and encoded rasters equal on the device.
  - `Cuda.WindSeriesDirectionChangeMatchesCpu`: three entries with direction changes on synthetic-01, seeds 11, 22, 33, within 0.01.
  - `Cuda.WindSeriesDoesNotDependOnBatchSize`: several batches give the same result (each batch starts again from entry 0).

## Tasks

- [ ] **Task 1:** parsing (`request.hpp`, `request.cpp`), tests in `test_inputs.cpp`. Commit `feat(sim): read wind_series in request schema 2`.
- [ ] **Task 2:** first step, tables per entry, CPU switch (`engine.hpp`, `engine_cpu.cpp`, `precompute.hpp`), tests in `test_engine.cpp`. Commit `feat(sim): apply the wind series step by step on the cpu`.
- [ ] **Task 3:** CLI run-length check, first steps, domain flag; tests in `test_cli.cpp`. Commit `feat(sim): check the wind series against the run in the cli`.
- [ ] **Task 4:** CUDA tables and switch (`engine_cuda.cu`), tests in `gpu/test_cuda_engine.cpp`. Commit `feat(sim): apply the wind series on cuda`.
- [ ] **Task 5:** `docs/engine-interface.md`, `docs/model/spread-model.md` (inputs and limitations), `docs/testing.md`. Commit `docs(sim): document wind_series`.
- [ ] **Task 6:** verification: full CPU suite, probability baseline against the base commit, CPU timing of a 48-entry series against `wind` on synthetic-01 (200 members, 2,000 steps), GPU suite on the homelab when its GPU is free.
