# A1 part 2: engine contract for real time and horizons, implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The engine accepts config schema 2 and request schema 2, reports real time per run, and writes probability-by-horizon rasters, on CPU and CUDA alike.

**Architecture:** Config and request parsing stay strict and versioned: schema 1 inputs give byte-identical outputs to today. The wind factor table becomes per fuel class (computed once on the host, shared by both engines). Horizon counts are integer counters per cell and horizon, filled at ignition time on the CPU and in the accumulate kernel on CUDA. The CLI computes the run's `time_step_s` from the config and the landscape, checks horizons against the run's length, and writes the new rasters and manifest fields.

**Tech Stack:** C++17, CUDA, yaml-cpp, nlohmann/json, GoogleTest, CMake.

**Spec:** `docs/decisions/ADR-0029-real-time-and-wind-series.md`, items 1 (step per metre), 3 (wind coefficient per class), 4 (domain flag), 8, 9 (horizons), 13 (engine schema maximum), and "Compatibility and rollout" (versions).

## Global Constraints

- **Schema 1 is frozen.** A schema 1 config and a schema 1 request give byte-identical `burn_probability.tif` and `arrival_time_mean.tif` to the engine on `main` (the determinism tests and baselines must pass unchanged).
- **Exit codes keep their meaning.** Malformed or out-of-schema input is 2; above an operator cap (`--max-ensemble`, `--max-steps`, `--max-cells`) is 4. No new exit code.
- **Out of scope here:** `wind_series` (A3, WIL-155), the calibrated values and the switch of `config/spread_model.yaml` to `0.4-calibrated` (part 3), the API, worker and web (part 4). `config/spread_model.yaml` stays schema 1, `0.3-provisional`, in this PR.
- **CUDA tests run on the homelab GTX 1660** (`ssh velislav@homelab`, toolkit in `~/cuda-12.9`, build dir `sim/build-sm75`); CI's GPU job runs only on pushes to `main` with the laptop on mains power.
- Commit subjects: `type(scope): lowercase text`, at most 72 characters, no period, no AI attribution. No personal data in code, docs or PRs.

## Decisions this plan fixes (the ADR leaves them open)

- **Config schema 2 keys:** `schema_version: 2`, `model_version`, `time_basis` (non-empty string, `calibrated-0.4` in part 3), `step_s_per_m` (> 0), `neighborhood`, `max_ignition_probability`, `slope_coefficient`, `fuel_moisture_fraction`, `calibrated_domain: { wind_speed_ms: { min, max }, cell_sizes_m: [ ... ] }`, and `fuel_classes.<code>: { name, base_ignition, burn_steps, wind_coefficient }`. Top-level `wind_coefficient` and `time_step_s` are unknown keys in schema 2.
- **Schema 1 in the new fields:** every class gets the top-level `wind_coefficient`; `time_step_s` is the config value; `time_basis` is `approximate-grass-12s` (ADR-0023's scale); there is no calibrated domain, so `outside_calibrated_domain` is `true`.
- **A run's step:** schema 1 → `config.time_step_s`; schema 2 → `step_s_per_m × landscape.cell_size_m`.
- **Domain flag (schema 2):** `true` when `wind.speed_ms` is below `min` or above `max`, or `cell_size_m` is not in `cell_sizes_m` (compared within 1e-6 m).
- **Request schema 2:** schema 1 fields plus optional `horizons_min`. `max_steps` schema maximum 50,000 (above it: exit 2); above `--max-steps`: exit 4. A schema 1 request keeps today's checks, and in addition `max_steps` above 1,000 is exit 2 when `--max-steps` allows it (it needs schema 2).
- **`horizons_min` shape (parser, exit 2):** a JSON array of 1 to 6 integers, each at least 1, strictly increasing. In a schema 1 request it is an unknown field.
- **Horizon against the run (CLI, after the landscape loads, exit 2):** `minutes × 60 ≤ max_steps × time_step_s`.
- **Horizon step limit:** `H = max { t ≥ 0 : t × time_step_s ≤ minutes × 60 }`, computed on the host in double and corrected by ±1 so the inequality holds exactly. A cell counts for a horizon in a member when its ignition step `t ≤ H`. The ignition cell has `t = 0` and counts for every horizon.
- **Manifest (schema_version stays 1, fields are additive):** `model_version`, `time_step_s`, `time_basis`, `outside_calibrated_domain`, and when horizons were requested, `horizons: [{ "minutes": m, "file": "burn_probability_<m>min.tif" }]`. `outputs` lists every file written, horizon files included.

## Review Focus

1. A schema 1 config written as schema 2 with the same coefficient in every class must give byte-identical rasters: a wrong table index would pass most other tests. Pinned in Task 2.
2. A horizon equal to the run's length must give a raster byte-identical to `burn_probability.tif`: catches off-by-one in `H` and a missing ignition cell. Pinned in Task 3.
3. A step length such as 6.000000000000001 s (from `0.2 × 30.000000000000004`) must not drop the last step from a horizon. Pinned in Task 3 with a non-integral cell size.
4. CUDA horizons with several batches must equal the single-batch result. Pinned in Task 4.
5. A schema 1 request with `max_steps` 1,500 and `--max-steps 28800` must fail with exit 2, not run. Pinned in Task 1.

---

### Task 1: config schema 2 and request schema 2 parsing

**Files:**
- Modify: `sim/include/wildfire/config.hpp`, `sim/src/config.cpp`, `sim/include/wildfire/request.hpp`, `sim/src/request.cpp`
- Test: `sim/tests/test_inputs.cpp`

**Interfaces:**
- Produces:
  - `FuelClass::wind_coefficient` (double).
  - `ModelConfig::schema_version` (int), `step_s_per_m` (double, 0 for schema 1), `time_basis` (std::string), `has_calibrated_domain` (bool), `domain_wind_min_ms`, `domain_wind_max_ms` (double), `domain_cell_sizes_m` (std::vector<double>).
  - `double ModelConfig::run_time_step_s(double cell_size_m) const`.
  - `bool ModelConfig::outside_calibrated_domain(double wind_speed_ms, double cell_size_m) const`.
  - `Request::schema_version` (int), `Request::horizons_min` (std::vector<int>), `Request::horizon_steps` (std::vector<int>, filled by the CLI).
  - `constexpr std::int64_t kSchemaMaxSteps = 50000;` and `kSchema1MaxSteps = 1000;` in `request.hpp`.

- [ ] **Step 1: failing tests** in `test_inputs.cpp`:
  - `Config.SchemaTwoLoads`: a schema 2 text gives `schema_version == 2`, `step_s_per_m == 0.2`, per-class `wind_coefficient`, `time_basis`, the domain values; `run_time_step_s(30.0) == 6.0`; `outside_calibrated_domain(6.0, 30.0) == false`, `(1.0, 30.0) == true`, `(13.0, 30.0) == true`, `(6.0, 45.0) == true`.
  - `Config.SchemaOneFillsTheNewFields`: the repository config gives every defined class `wind_coefficient == 0.07`, `run_time_step_s(30.0) == 12.0`, `time_basis == "approximate-grass-12s"`, `outside_calibrated_domain(6.0, 30.0) == true`.
  - `Config.InvalidSchemaTwoIsExitTwo`: exit 2 for a missing class `wind_coefficient`, a top-level `wind_coefficient`, `time_step_s` present, `step_s_per_m: 0`, `min > max`, an empty `cell_sizes_m`, a negative cell size, an empty `time_basis`, `schema_version: 3`.
  - `Request.SchemaTwoWithHorizonsParses`: `horizons_min: [60, 180]` and `max_steps: 7200` parse with `--max-steps 28800`.
  - `Request.HorizonShapeErrorsAreExitTwo`: `[]`, seven entries, `[0]`, `[60, 60]`, `[180, 60]`, `[1.5]`, `"60"`, and `horizons_min` in a schema 1 request.
  - `Request.StepLimitsBySchema`: schema 2 `max_steps` 50,001 → 2; schema 2 2,000 with the default cap → 4; schema 1 1,500 with cap 28,800 → 2; schema 1 1,500 with the default cap → 4 (today's behaviour).
- [ ] **Step 2:** build and run `ctest -R "Config|Request"`; the new tests fail.
- [ ] **Step 3:** implement the parsing. Keep one `only_keys` list per schema; schema 1 code paths unchanged.
- [ ] **Step 4:** the tests pass, and all other engine tests still pass.
- [ ] **Step 5:** commit `feat(sim): read config and request schema 2`.

### Task 2: wind factor per fuel class

**Files:**
- Modify: `sim/src/precompute.hpp`, `sim/src/engine_cpu.cpp`, `sim/src/engine_cuda.cu`
- Test: `sim/tests/test_engine.cpp`

**Interfaces:**
- Produces: `Precomputed::wind[256][kNeighbourCount]`, indexed by the target cell's fuel code. CUDA: `__constant__ double c_wind[256 * kNeighbourCount]`.

- [ ] **Step 1: failing tests:**
  - `Ensemble.SchemaTwoWithEqualCoefficientsMatchesSchemaOne`: on the test landscape with wind 8 m/s, 200 members, the schema 1 test config and its schema 2 translation (same coefficient in each class) give byte-identical `burn_probability` and `arrival_time_mean`.
  - `Ensemble.WindCoefficientIsPerClass`: a grid of two fuel classes side by side with equal `base_ignition`; with wind blowing across both, the class with coefficient 0.3 burns further downwind than the class with 0.
- [ ] **Step 2:** run; the first test fails to compile or fails.
- [ ] **Step 3:** implement. The probability uses `pre.wind[fuel_j][n]` on the CPU and `c_wind[fuel_j * 8 + n]` on CUDA.
- [ ] **Step 4:** all engine tests pass, determinism tests unchanged.
- [ ] **Step 5:** commit `feat(sim): one wind coefficient per fuel class`.

### Task 3: horizon counts on the CPU, and the CLI outputs and manifest

**Files:**
- Modify: `sim/include/wildfire/engine.hpp`, `sim/src/engine_cpu.cpp`, `sim/src/cli.cpp`
- Test: `sim/tests/test_engine.cpp`, `sim/tests/test_cli.cpp`

**Interfaces:**
- Consumes: Task 1's `run_time_step_s`, `outside_calibrated_domain`, `horizons_min`, `horizon_steps`.
- Produces:
  - `EnsembleResult::horizon_counts` (`std::vector<std::vector<std::uint32_t>>`, one per horizon, each sized rows × cols).
  - `std::vector<float> member_fraction(const std::vector<std::uint32_t>& counts, int ensemble_size)` (`burn_probability` calls it).
  - `int horizon_step_limit(int minutes, double time_step_s)`.

- [ ] **Step 1: failing tests:**
  - `Horizon.StepLimit`: `horizon_step_limit(60, 6.0) == 600`, `(60, 7.0) == 514`, `(1, 61.0) == 0`, and with `time_step_s = 0.2 * 30.000000000000004` and 60 minutes the limit is 599 or 600, whichever satisfies `t × dt ≤ 3600` exactly.
  - `Horizon.CertainSpreadCountsByStep`: the certain-ignition config on a 1 × 9 strip, ignition in the middle, horizon limits 0, 1 and 2 steps: counts are the ignition cell only, then ±1, then ±2 cells.
  - `Horizon.RunLengthEqualsBurnProbability`: with a horizon at the run's length, the horizon fraction is byte-identical to `burn_probability`.
  - `Cli.ManifestHasTimeFields`: schema 1 config: `model_version`, `time_step_s == 12`, `time_basis == "approximate-grass-12s"`, `outside_calibrated_domain == true`, no `horizons`. Schema 2 config with the fixture landscape: `time_step_s == step_s_per_m × cell_size_m` and the flag by wind.
  - `Cli.WritesHorizonRasters`: a schema 2 request with `horizons_min: [1, 2]` writes `burn_probability_1min.tif` and `burn_probability_2min.tif` on the landscape grid, lists them in `outputs` and in `horizons`, values in [0, 1] and not above `burn_probability.tif` cell by cell.
  - `Cli.HorizonPastRunIsExitTwo`: a horizon with `minutes × 60 > max_steps × time_step_s` exits 2 and writes no output file.
  - `Cli.MissingHorizonCountsIsExit5BeforeWritingOutputs`: a runner that returns no horizon counts gives exit 5 and an empty `--out`.
- [ ] **Step 2:** run; they fail.
- [ ] **Step 3:** implement. The CPU adds to each horizon whose limit is at least the ignition step, at ignition time; the ignition cell is counted at the start of each member. The CLI fills `horizon_steps`, checks the results' sizes with the other completeness checks, then writes files and the manifest.
- [ ] **Step 4:** all engine tests pass.
- [ ] **Step 5:** commit `feat(sim): write burn probability by horizon`.

### Task 4: horizon counts on CUDA

**Files:**
- Modify: `sim/src/engine_cuda.cu`
- Test: `sim/tests/gpu/test_cuda_engine.cpp`

- [ ] **Step 1: failing tests:**
  - `Cuda.HorizonsMatchCpu`: on the fixture and synthetic landscapes with horizons at a quarter, half and all of the run, each CUDA horizon raster is within the burn-probability equivalence tolerance of the CPU raster.
  - `Cuda.HorizonsDoNotDependOnBatchSize`: the same run with `max_batch_members` 7 and unlimited gives identical horizon counts.
  - `Cuda.SchemaTwoMatchesCpu`: a schema 2 config with different coefficients per class matches the CPU within tolerance.
- [ ] **Step 2:** build on the homelab (`-DWILDFIRE_ENABLE_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=75`); they fail.
- [ ] **Step 3:** implement. Horizon limits in `__constant__ std::uint32_t c_horizon_steps[6]`; one device counter buffer of horizons × cells; the accumulate kernel counts, per member, cells with state ≠ 0 and arrival ≤ the limit. Device memory per member does not change.
- [ ] **Step 4:** all GPU tests pass on the homelab, with the run time of the largest existing GPU test noted in the PR.
- [ ] **Step 5:** commit `feat(sim): horizon counts on cuda`.

### Task 5: documentation and PR

**Files:**
- Modify: `docs/engine-interface.md` (new section "Contract v2 additions (ADR-0029)": config schema 2, request schema 2, horizon outputs, manifest fields, the step rule for `time_step_s`), `docs/model/spread-model.md` (wind coefficient per class; the step per metre), `docs/testing.md` (regenerated).

- [ ] **Step 1:** write the docs; run `python scripts/docs/testing_evidence.py`.
- [ ] **Step 2:** open the PR on branch `feat/WIL-154-engine-contract`; Codex review; merge under the manager rule.
