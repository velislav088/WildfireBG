# A1 part 3: calibration of the spread model to published spread rates, implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A reproducible script fits `base_ignition`, `wind_coefficient`, `slope_coefficient` and `burn_steps` per fuel class (one `slope_coefficient` for all classes until Amendment 2) to published spread rates. It verifies the fit with the real engine on 30 m and 60 m grids, and writes the calibrated config, `docs/model/calibration.md` and its JSON results.

**Architecture:** Two pure modules and one runner.
- `fire_targets.py` gives the published head-fire speed for each class, wind and slope.
- `calibrate_spread.py` holds the measurement, table, fit and pass logic as pure functions, plus a runner that drives `wildfire-sim`.

On uniform ground with the wind blowing straight upslope, every neighbour's ignition probability is `min(base × exp(cos θ × k), 0.95)` with `k = wc × V + sc × tan α`. So the median-front speed depends only on `(burn_steps, base, k)`. The runner measures a table of that speed with the engine. The fit interpolates in the table. Engine runs with the fitted values then decide pass or fail; the table never does.

**Tech Stack:** Python 3.12, numpy, rasterio, PyYAML (`scripts/data/requirements.txt`), the CUDA engine on the homelab GTX 1660.

**Spec:** `docs/decisions/ADR-0029-real-time-and-wind-series.md`, section 1 items 1 to 7 and Amendments 1 and 2.

**Revised on 11 December (Amendment 2):** the first full run failed on slope points with one `slope_coefficient` for all classes. The fit below is now joint per class, with the eighth-power objective; the engine change is PR #213. The downhill report is new.

## Global Constraints

- **Targets:** at moisture D1L1 (dead 3/4/5 %, live herbaceous 30 %, live woody 60 %), with 10 m open wind.
  - **Grass:** Cheney 1998 with the Cruz 2015 curing factor, dead moisture 3 %, curing 100 %. Upslope it is multiplied by `2^(slope/10)` (McArthur, Noble et al. 1980).
  - **Shrub, forest and cropland:** Rothermel as BehavePlus computes it (firelab/behave), with SH2, TU1 and GR1. Wind converts from 10 m to 20 ft (÷ 1.15), then to midflame with Andrews' factor: unsheltered for SH2 and GR1, sheltered for TU1 with the reference stand (15 m, cover 0.5, crown ratio 0.4). No wind limit, as in BehavePlus by default.
  - **GR2:** reported for grass, not fitted.
- **Sweep:**
  - wind 0, 2, 4, 6, 9, 12 and 15 m/s; only 2 to 12 count;
  - slope 0°, 10° and 20°, uphill in the wind direction;
  - a point counts only if its target is at most 240 m/min (the cutoff);
  - 200 members.
- **Pass, per class:** over the counted points, the median absolute relative error is at most 25 % and the largest is at most 50 %, on the 30 m and on the 60 m grid.
- **Step:** `step_s_per_m = 0.2`. In cells per step, a speed `v` (m/min) is `v × 0.2 / 60` on every grid.
- **`burn_steps` floor (Amendment 1):** `ceil(60 / (v_min × 0.2))`, where `v_min` is the class's smallest counted flat target. The ladder is 1, 2, 4, 8 and 16 times the floor.
- **Outputs:**
  - the calibrated config goes to `config/spread_model-0.4.yaml`;
  - `config/spread_model.yaml` stays `0.3-provisional` until part 4 switches it together with the API and web. `main` must stay deployable.
- **GPU work:** runs on the homelab, in the separate clone `~/wf-test` with a separate venv `~/wf-calib-venv`. Production files on the homelab are not touched.
- **Commits:** subjects in the form `type(scope): lowercase text`, no AI attribution. No personal data anywhere. Before every push, run the privacy check in the worktree being pushed.

## Decisions this plan fixes

- **Probe landscape:**
  - one class, 61 rows × 161 columns;
  - elevation is a plane rising east, `x_m × tan α`;
  - ignition at (30, 20), wind toward 90°;
  - written with `geotiff_subset.geotiff_bytes`;
  - cell 30 m, or 60 m for the grid check.
- **Median front:** the largest `d ≥ 1` such that some cell in rows 27 to 33, column `20 + d`, has burn probability at least 0.5. It is 0 if no such cell exists.
- **Horizons for one probe:**
  - predict the speed `v` in cells per step (from the target, or from the table's neighbours);
  - set `T = clamp(ceil(60 / v), 60, 45000)` steps;
  - turn `T` into whole minutes up to `m6` (at least 6), and use horizons `m6 × i / 6` for i = 1 to 6, each rounded up to a whole minute and kept strictly increasing;
  - `max_steps = m6 × 60 / dt`.
- **Speed:**
  - the least-squares slope of front (cells) against horizon steps, over the last 4 horizons whose front is under 135 cells;
  - if fewer than 3 remain, rerun with `T` halved;
  - if the last front is under 10 cells and the run was shorter than 45,000 steps, rerun with `T`
    four times longer. A slow fire must not be taken for a dead one;
  - at most 4 reruns. A last front still under 10 cells means the point is "stalled", with speed 0.
- **Extinction share:** `1 − p`, where `p` is the full-run burn probability 3 cells downwind of the ignition. It is reported as "died before 3 cells".
- **Table:** for each class and each `burn_steps` it needs:
  - `k` from 0 to 4 in steps of 0.5 (9 values);
  - 10 log-spaced `base` values, from `v_lo / (6 e^4) / 2` to `min(0.95, 2 v_hi / 6)`. Here `v_lo` and `v_hi` are the class's smallest and largest counted targets, in cells per step;
  - seed 42.
- **Table edge:** if a fitted `base` or `k` (wind or slope) lies within one table step of the table's edge, the runner extends the table once:
  - by two steps of `k`, or by a factor of 4 in `base` on that side;
  - then it fits again.
  If the fit is still on the edge, that class fails.
- **Fuel-boundary check (Amendment 1, reported, not a pass rule):**
  - pairs: grass to forest, forest to grass, grass to shrub, shrub to forest;
  - flat 30 m ground, with the boundary 10 cells east of the ignition, and wind 6 m/s toward it;
  - a run twice as long as the targets need to cross the first fuel and 30 cells of the second;
  - report the share of members that reached 5 cells past the boundary, and the median-front speed
    past it, beside the uniform speed of the second fuel.
- **Steep-cell share:** per landscape, the share of cells with fuel code 1 to 4 whose slope exceeds 20°. The slope is `atan(|∇z|)`, with `np.gradient(elevation, cell_size)`.
- **Interpolation:** bilinear in (`log base`, `k`) on `log speed`. A stalled cell of the table makes any interpolation that uses it "stalled".
- **Fit, per class and `burn_steps` (Amendment 2):**
  - minimise the sum over all counted points, flat and slope, of `|log S(base, wc·V + sc·tan α) − log target|⁸`;
  - search `wc` on 0 to 0.40 in steps of 0.01 and `sc` on 0 to 8 in steps of 0.1; for each pair find `log base` with a 21-point scan of the table's range followed by 30 golden-section steps around the best point;
  - a stalled prediction costs `|log 1e-6|⁸`;
  - a fitted `wc` or `sc` on a bound of its range is flagged in the report.
- **`burn_steps` per class:** the smallest ladder value whose engine verification, on every counted point at 30 m (seed 7), passes the bound.
- **Slope:** fitted per class with the other two values (Amendment 2 removed the single slope fit).
- **Downhill (reported, not counted):** each fitted class at 2, 6 and 12 m/s, 10° and 20° downhill with the wind, on 30 m, beside its flat speed. The probe plane falls east, with its east edge at 0 m.
- **Final verification** (seed 7, 30 m and 60 m, every sweep point, counted or not) decides pass or fail per class. Nothing iterates after it. A failing class stops part 3: no config is written, and the report shows the failure for the maintainer.
- **Results:**
  - the generated report is `docs/model/calibration.md`, with its data in `docs/model/calibration-results.json`;
  - the JSON holds the targets, table metadata (not every row), the fitted values, and every verification point (target, speed, error, extinction share, counted or why not);
  - the steep-cell share is computed for every landscape directory given with `--landscape` (`data/landscapes/kresna` and `data/synthetic/synthetic-01`).
- **Resuming:** the runner caches each engine probe in `<work>/probes/<sha1 of config+request>.json`, so a rerun resumes.

## Review Focus

1. A `burn_steps` floor that is too low for grass (8 steps) must not make the fit pick a stalled table cell. Stalled cells are excluded from interpolation, and the fit's cost function penalises them. Pinned in Task 2.
2. A slope point whose target is over 240 m/min must be listed with its target and never enter the fit or the pass statistic. Pinned in Task 2.
3. A front that reaches the grid edge before the last horizon must not lower the measured speed. The edge rule drops those horizons. Pinned in Task 2.
4. Fitting on the 30 m table and then verifying at 60 m must use the 60 m step (12 s) in the request's horizons. Horizon minutes at 60 m differ from those at 30 m. Pinned in Task 3.
5. Rothermel's dynamic transfer at exactly 30 % herbaceous moisture must move all herbaceous load to dead (`1.333 − 1.11 × 0.30 = 1.0`), including for TU1. Pinned in Task 1.

---

### Task 1: published targets (`scripts/data/fire_targets.py`)

**Files:** create `scripts/data/fire_targets.py` and `scripts/data/test_fire_targets.py`. In `sim/tests/CMakeLists.txt`, register `fire_targets` as a test with `SKIP_RETURN_CODE 77`, like `time_scale`.

**Interfaces (produces):**
- `FUEL_MODELS: dict[str, FuelModel]` (GR1, GR2, SH2, TU1, TL3) and `D1L1: dict[str, float]`;
- `fuelbed(fm, moisture=D1L1) -> Fuelbed` (fields `r0_ft_min`, `sigma`, `beta`, `beta_ratio`, `reaction_intensity`);
- `waf_unsheltered(depth_ft) -> float` and `waf_sheltered(canopy_height_m, cover, crown_ratio) -> float`;
- `rothermel_m_per_min(fm, wind10_ms, slope_deg, waf) -> float`;
- `cheney_m_per_min(wind10_ms, dead_moisture_pct=3.0, curing_pct=100.0) -> float`;
- `REFERENCES: dict[int, Reference]`, mapping class code to name, model text and WAF kind;
- `target_m_per_min(code: int, wind10_ms: float, slope_deg: float) -> float`;
- `cross_check_gr2(wind10_ms, slope_deg) -> float`.

Standard library only.

- [ ] **Step 1: write the tests:**
  - `cheney_m_per_min(12.0)` rounds to 235.5, `(2.0)` to 36.5, `(0.0)` to 0.7;
  - `waf_sheltered(15, 0.5, 0.4)` rounds to 0.173 (3 dp);
  - `waf_unsheltered(1.0)` rounds to 0.362;
  - the TU1 fuelbed at D1L1 has no live herbaceous particle left (all transferred);
  - `target_m_per_min` at 2 and 12 m/s, flat, to 2 dp: grass 36.5 and 235.5, shrub 0.90 and 7.42, forest 0.22 and 1.24, cropland 1.42 and 16.82;
  - forest at 6 m/s and 20° equals `rothermel_m_per_min(TU1, 6, 20, sheltered)`;
  - grass at 6 m/s and 10° is 2 × grass at 6 m/s flat;
  - speed rises with wind and with slope for every class (0 to 15 m/s, 0 to 20°).
- [ ] **Step 2:** run `python scripts/data/test_fire_targets.py`. Expected: it fails to import.
- [ ] **Step 3:** implement, from the scratch `rothermel.py` that the feasibility check used. Each formula carries a comment naming the behave function it follows.
- [ ] **Step 4:** run the tests. Expected: they pass.
- [ ] **Step 5:** commit `feat(data): published spread targets for the calibration`.

### Task 2: measurement, table, fit and pass (pure functions in `scripts/data/calibrate_spread.py`)

**Files:** create `scripts/data/calibrate_spread.py` (pure functions here; the runner comes in Task 3) and `scripts/data/test_calibrate_spread.py`, registered like Task 1, skipping with 77 without numpy.

**Interfaces (produces):**
- `cells_per_step(m_per_min: float) -> float`, which is `m_per_min × 0.2 / 60`;
- `burn_steps_floor(v_min_m_per_min: float) -> int` and `ladder(floor: int) -> list[int]`;
- `median_front(p: np.ndarray) -> int`, on a 61×161 array, per the rules above;
- `speed_from_fronts(steps: list[int], fronts: list[int]) -> float | None`, where None means "rerun with half T", 0.0 means stalled, and the edge rule applies;
- `horizon_minutes(v_cells_per_step: float, dt_s: float) -> list[int]`;
- `class SpeedTable` with `(burn_steps, bases, ks, speeds)` and `predict(base, k) -> float | None` (None means stalled);
- `fit_class(table, targets: list[tuple[float, float, float]]) -> tuple[float, float, float]`, from (wind, slope degrees, target cells/step) to (base, wc, sc);
- `fit_bounds(wc, sc) -> list[str]`;
- `counted(wind, target_m_per_min) -> bool`, which is `2 ≤ wind ≤ 12 and target ≤ 240`;
- `passes(errors: list[float]) -> bool`.

- [ ] **Step 1: write the tests:**
  - `burn_steps_floor(0.22) == 1364`, `burn_steps_floor(36.5) == 9`, and `ladder(9) == [9, 18, 36, 72, 144]`;
  - `median_front` on synthetic arrays: a band cell at column 45 with p 0.5 gives 25; a cell at 0.49 is ignored; a cell outside rows 27 to 33 is ignored;
  - `speed_from_fronts`:
    - fronts `[0, 5, 10, 15, 20, 25]` at steps `[10..60]` give 0.5;
    - fronts that reach 140 at the last two horizons are dropped, and the slope comes from the rest;
    - a last front of 8 gives 0.0;
  - `counted(6, 300) is False`, `counted(15, 10) is False`, `counted(2, 36.5) is True`;
  - `passes([0.1, 0.2, 0.49])` is True, `passes([0.1, 0.2, 0.51])` is False, and `passes([0.3, 0.3, 0.0])` is False (median 0.3);
  - fit recovery: build a `SpeedTable` from the function `S = 6 · base · exp(0.9 k)` with no stalls, give `fit_class` targets made with base 0.001, wc 0.2 and sc 1.5 at the five winds and 0°, 10° and 20°, and expect base within 2 %, wc within 0.005 and sc within 0.05;
  - a table with a stalled corner: the fit never returns a (base, wc) whose predictions use it;
  - the objective: `_cost([2, 1], [1, 1]) == log(2)⁸`, and a stalled prediction costs more than any finite one;
  - `fit_bounds` flags a coefficient on either bound of its range.
- [ ] **Step 2:** run. Expected: import fails.
- [ ] **Step 3:** implement.
- [ ] **Step 4:** run. Expected: they pass.
- [ ] **Step 5:** commit `feat(data): fit and pass rules of the calibration`.

### Task 3: the runner and the report

**Files:** modify `scripts/data/calibrate_spread.py` (add `main`, the engine probe, the config writer and the report writer) and `scripts/data/test_calibrate_spread.py`.

**Interfaces (consumes):** Task 1 `target_m_per_min`, `cross_check_gr2` and `REFERENCES`; all of Task 2.

**CLI:** `python scripts/data/calibrate_spread.py --engine <path> --device cuda|cpu --work <dir> --landscape <dir>... [--classes 1,2,3,4] [--out-config config/spread_model-0.4.yaml] [--out-doc docs/model/calibration.md]`.

- [ ] **Step 1: write the tests:**
  - `write_probe_landscape(dir, code, slope_deg, cell_m)`: elevation at column `c` is `c × cell_m × tan α` (float32), and `manifest.json` has the cell size;
  - `probe_request(...)` at 60 m with `v` = 0.5 cells per step: the horizons follow `dt = 12 s`, and `max_steps = m6 × 5`;
  - `config_yaml(fits, sc, burn_steps)`:
    - it parses with `yaml.safe_load`;
    - it has `schema_version: 2`, `model_version: "0.4-calibrated"`, `time_basis: calibrated-0.4`, `step_s_per_m: 0.2`, `fuel_moisture_fraction: 1.0`, and the domain `{2, 12}` with `[30, 60]`;
    - every class carries a comment naming its reference model;
  - `report_markdown(results)` holds one row per verification point, the fitted values, the extinction shares and the steep-cell share per landscape;
  - when a class failed, it says "FAILED" and `config_yaml` is not called (the runner returns exit 3).
- [ ] **Step 2:** run. Expected: they fail.
- [ ] **Step 3:** implement:
  - the probe runs `wildfire-sim run --device <d> --no-verify --max-steps 50000` with a schema 2 request (`horizons_min`) and reads the horizon rasters with rasterio;
  - each probe is cached by hash;
  - `main` runs the stages in the order of "Decisions this plan fixes";
  - log one JSON line per probe to stderr.
- [ ] **Step 4:** run the tests, then a CPU smoke run on one class with a reduced table, behind `--quick` (k 0 to 4 in steps of 2, 4 bases, winds 2 and 12, 30 m only). Expected: it finishes and writes a report marked "quick, not a calibration".
- [ ] **Step 5:** commit `feat(data): calibration runner and report`.

### Task 4: run the calibration on the homelab GPU, and the CPU/CUDA check

**Files:**
- create `config/spread_model-0.4.yaml`, `docs/model/calibration.md` and `docs/model/calibration-results.json` (all generated);
- modify `sim/tests/gpu/test_cuda_engine.cpp`: add `Cuda.CalibratedConfigMatchesCpu`, which runs `check_equivalence` with `config/spread_model-0.4.yaml` on synthetic-01, after `WILDFIRE_REPO_CONFIG_04` is defined in `sim/tests/CMakeLists.txt`;
- modify `docs/testing.md` (regenerate it).

- [ ] **Step 1:** set up the homelab:
  - in `~/wf-test`, check out the branch and build `sim/build-sm75` with CUDA, arch 75;
  - create `~/wf-calib-venv` with `pip install -r scripts/data/requirements.txt`.
- [ ] **Step 2:** start the full run in the background with `nohup`, work dir `~/wf-calib-work`, landscapes `~/WildfireBG/data/landscapes/kresna` (read-only) and the generated synthetic-01, and log to `~/wf-calib-work/run.log`. Expected: it finishes in a few hours with exit 0 (all classes pass) or 3 (a class failed).
- [ ] **Step 3: if exit 3:** stop and bring the report to the maintainer (ADR rule). Do not commit a config.
- [ ] **Step 4: if exit 0:**
  - copy the three generated files back;
  - add the GPU test and run the `gpu` label on the homelab. Expected: every test passes, the new one within the 0.01 tolerance;
  - run the CPU engine suite locally. Expected: 91 or more tests pass.
- [ ] **Step 5:** Codex reviews the method and the numbers (WIL-141). Fix its findings, then open the PR and commit `feat(model): calibrated spread model 0.4 to published rates`.
