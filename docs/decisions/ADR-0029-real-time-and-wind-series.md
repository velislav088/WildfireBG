# ADR-0029: Real time per step, and wind that changes over time

- **Status:** Proposed, 9 December 2026. Waiting for the maintainer's acceptance (WIL-153).
- **Date:** 2026-12-09
- **Deciders:** velislav088 accepts or rejects. Prepared by Claude Code.
- **Amends, if accepted:** ADR-0023 (the approximate 12-second scale) and ADR-0024 (the API stays in
  steps). Changes the contracts `docs/engine-interface.md`, `docs/api.md` and the schema of
  `config/spread_model.yaml`.
- **Related:** `docs/model/spread-model.md`, `docs/model/plausibility.md`, `docs/model/validation.md`,
  `scripts/data/time_scale.py`, Linear WIL-154 (A1), WIL-155 (A3), WIL-156 (A2)

## Context

The olympiad scope (approved on WIL-150) promises one sentence: *where will this fire be in 3 hours,
who should be warned, and which protected areas are at risk*. The model cannot say "3 hours" today:

- **A step has no calibrated duration.** ADR-0023 shows about 12 seconds per step, taken from one
  published grass model (Cheney, Gould and Catchpole, 1998) at wind of 3 to 12 m/s and good to about
  a factor of two. It was never checked for shrub or forest. The Кресна demo is mostly forest: its
  400 steps are 80 minutes at that scale and burn about 2,900 ha, while the real fire of August 2017
  burned 2,175 ha in five to six days (`validation.md`). For forest the scale is wrong by about two
  orders of magnitude.
- **The ignition probabilities are not fitted to any spread rate.** `base_ignition`, `wind_coefficient`
  and `slope_coefficient` are provisional (`config/spread_model.yaml`, model 0.3-provisional).
- **Wind is one constant.** The real Кресна fire's wind turned, and on 26 August it turned the fire
  toward firefighters (`validation.md`). The engine cannot represent that, and Phase A's back-test
  (A2) needs hourly ERA5 wind.

All cells advance together in this cellular model, so a step cannot last longer in forest than in
grass. Real time therefore has to come from the **probabilities**: at one fixed step length, each
fuel class must spread at a realistic speed.

## Options for real time

**T1. Keep the 12-second grass scale.** Nothing changes. Rejected: the forest numbers stay wrong by
two orders of magnitude, and "in 3 hours" stays unsayable.

**T2. Fit the step length to observed fires.** Take the FIRMS detection times of one or two Bulgarian
fires and choose the step length that matches. Rejected as the main method: one or two fires give one
or two numbers. Fitting to Кресна would also use up A2, which is then no longer an independent test.

**T3. Calibrate the model to published rate-of-spread models (recommended).** Fix one step length.
For each fuel class, fit `base_ignition`, then fit `wind_coefficient` and `slope_coefficient` once
for the whole model. The goal: the model's mean head-fire speed over a range of wind and slope
matches a published surface-fire model for that fuel.

- **Shrub, forest and cropland:** Rothermel's surface fire spread model (Rothermel, 1972, USDA Forest
  Service Research Paper INT-115) with the standard fuel models of Scott and Burgan (2005, USDA RMRS-GTR-153).
  Both are US Government works, so their equations and tables may be used and cited.
- **Grass:** Cheney, Gould and Catchpole (1998), already used by ADR-0023, with Rothermel as a cross-check.
- **The fit:** a sweep of the parameters on the GPU, scripted and repeatable, with the residual error
  published per fuel class and wind speed.
- **No fitting to real fires.** Кресна (A2) and any second fire (A4) are used only to *test* the
  calibrated model, never to fit it.

**T4. Replace the cellular model with a deterministic spread solver.** Rothermel rates of spread with
a minimum-travel-time or level-set solver, which is how FARSITE and FlamMap work, plus random
perturbations for the ensemble. It is the most standard physics, but it rewrites the engine, its CUDA
kernels and their equivalence tests six weeks before the feature freeze. It goes in the report as
future work.

## Decision (proposed)

### 1. Real time: option T3

1. **The step length becomes a calibrated parameter:** `time_step_s`, chosen in A1 so that the
   fastest fuel at the highest wind still spreads less than one cell per step. The value and its
   reason go into `spread-model.md`.
2. **Each fuel class names its reference model** in `config/spread_model.yaml`. The candidates below
   are decided in A1, with the reason for each:

   | Class | Candidate reference model |
   |---|---|
   | grass | Cheney 1998, and Scott & Burgan GR2 |
   | shrub | Scott & Burgan SH2 |
   | forest | Scott & Burgan TL3 or TU1, the timber litter or understory type closest to Bulgarian oak and pine stands |
   | cropland_low | Scott & Burgan GR1 |

3. **One fuel moisture scenario:** a dry summer day, stated in full. `fuel_moisture_fraction` stays
   a single constant, as today. Moisture per cell or per day stays a known limitation.
4. **The calibration is reproducible:** `scripts/data/calibrate_spread.py` runs the sweep and writes
   `docs/model/calibration.md`. That page holds the target curves, the fitted values, the residuals
   per fuel and wind, and the test that the CPU and CUDA engines still agree. The model version
   becomes `0.4-calibrated`.
5. **The calibration is honest about its limits.** The model has a sharp threshold in moisture
   (`spread-model.md`, "Known limitations"), so a fit holds only near the chosen scenario. The
   residuals are published. Calibrating to a published model is not validation against real fires;
   that is A2's job.

### 2. Time in the contracts

6. **The engine and the arrival raster stay in steps.** `arrival_time_mean.tif` does not change, so
   old runs stay readable. `run_manifest.json` gains `time_step_s` (number) and `time_basis` (string,
   for example `"calibrated-0.4"`; the old `"approximate-grass-12s"` scale is the default for runs
   made before this ADR).
7. **The API reports the step length.**
   - `GET /v1/runs/{id}/result` gains the required fields `time_step_s` and `time_basis`. For runs
     stored before this change, the API fills in `12` and `"approximate-grass-12s"`.
   - **ADR-0024's "the API stays in steps" stays true**, because rasters and `max_steps` are still in
     steps. Clients convert with `time_step_s` from the run itself, not from a constant.
8. **The web app shows hours and minutes**, from the run's `time_step_s`. It keeps "≈", and keeps a
   link to `calibration.md` that says what the time is based on. ADR-0023's constant and its unit test
   are replaced by the value carried with each run.
9. **`max_steps` stays capped at 1,000.** If the calibrated step is so short that 1,000 steps cover
   less than 12 hours, A1 proposes a new cap and its cost on the GPU, in a separate amendment for the
   maintainer.

### 3. Wind that changes over time

10. **The request accepts either `wind`, as today, or `wind_series`, never both.**

    ```json
    "wind_series": [
      { "from_minute": 0,   "speed_ms": 6.0, "toward_deg": 225.0 },
      { "from_minute": 120, "speed_ms": 9.0, "toward_deg": 90.0 }
    ]
    ```

    Rules:
    - 1 to 48 entries.
    - The first entry has `from_minute` 0, and the values strictly increase.
    - Speed and direction follow the same rules as `wind`.
    - Each entry holds until the next one.
11. **The engine applies the series step by step.** The entry in force at step `t` is the last one
    whose `from_minute * 60 <= (t - 1) * time_step_s`. A series with one entry is byte-identical to
    the same `wind` object; a test pins this. CPU and CUDA stay within the equivalence tolerance,
    with a test for a direction change.
12. **API:** `POST /v1/runs` accepts `wind_series` under the same rules. The idempotency key covers
    it, and the result echoes it. Errors: `422 validation_error` for a malformed series, and
    `422 limit_exceeded` past 48 entries.
13. **Map:** a small editor for up to six wind changes. A2 sends a full ERA5 series through the API
    or the engine CLI.

## Consequences

- **Good:** "the fire reaches X in about 3 hours" becomes a statement with a published basis and
  published error. A2 can test timing as well as shape. The wind series makes real weather usable,
  for example an ERA5 or forecast series.
- **Cost:** A1 is 8 points and A3 is 8 points (Linear). The calibration sweep needs a GPU machine for
  a few hours.
- **Risk:**
  - The cellular model may not be able to match a published rate for every fuel and wind at once.
    The residuals then show where it fails, and the app's wording stays cautious.
  - Results of the demo landscapes change. The report and the deck are updated in Phase D (WIL-165).
- **Compatibility:**
  - Old requests stay valid, and old stored runs are still served with the old basis.
  - No database migration is needed, unless the result fields are stored rather than read from the
    manifest. A1 decides; if a migration is needed, it is additive only.

## What the maintainer is asked to accept

1. **T3 for real time:** calibrate to published models, and test against real fires without fitting
   to them.
2. **The contract changes** in items 6 to 12: `time_step_s` and `time_basis` in the run manifest and
   the result; `wind_series` in the engine request and in `POST /v1/runs`.
3. **That `max_steps` stays at 1,000 for now** (item 9).

When accepted, this file's status line changes to "Accepted on <date>", and A1 and A3 start on
22 December.
