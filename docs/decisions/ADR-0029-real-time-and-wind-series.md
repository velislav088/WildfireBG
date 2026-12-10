# ADR-0029: Real time per step, and wind that changes over time

- **Status:** Proposed, 9 December 2026; revised on 10 December after Codex's review on PR #209.
  Waiting for the maintainer's acceptance (WIL-153). He accepted the first version on 10 December
  before the review arrived; the review found gaps that change what he accepted, so this version goes
  back to him. The changes are listed at the end.
- **Date:** 2026-12-10
- **Deciders:** velislav088 accepts or rejects. Prepared by Claude Code.
- **Amends, if accepted:** ADR-0023 (the approximate 12-second scale) and ADR-0024 (the API stays in
  steps). Changes the contracts `docs/engine-interface.md` (request and config schema version 2),
  `docs/api.md` and `config/spread_model.yaml`.
- **Related:** `docs/model/spread-model.md`, `docs/model/plausibility.md`, `docs/model/validation.md`,
  `scripts/data/time_scale.py`, Linear WIL-154 (A1), WIL-155 (A3), WIL-156 (A2), WIL-159 (B2)

## Context

The olympiad scope (approved on WIL-150) promises one sentence: *where will this fire be in 3 hours,
who should be warned, and which protected areas are at risk*. The model cannot say "3 hours" today:

- **A step has no calibrated duration.** ADR-0023 shows about 12 seconds per step, taken from one
  published grass model (Cheney, Gould and Catchpole, 1998) at wind of 3 to 12 m/s and good to about
  a factor of two. It was never checked for shrub or forest.
- **The Кресна demo shows the gap, but cannot measure it.** Its 400 steps are 80 minutes at the grass
  scale, while the real fire of August 2017 lasted five to six days. The 400 steps were an arbitrary
  cutoff, and the primary run did not overlap the observed scar at all (Jaccard 0.000 at threshold
  0.5, `validation.md`). So the forest error cannot be put into a number from this run. It shows only
  that the grass scale is not usable for forest.
- **The ignition probabilities are not fitted to any spread rate.** `base_ignition`, `wind_coefficient`
  and `slope_coefficient` are provisional (`config/spread_model.yaml`, model 0.3-provisional).
- **Wind is one constant.** The real Кресна fire's wind turned, and on 26 August it turned the fire
  toward firefighters (`validation.md`). The engine cannot represent that, and Phase A's back-test
  (A2) needs hourly ERA5 wind.
- **The front moves at most one cell per step.** Each step, a burning cell can ignite only its eight
  neighbours. The step must therefore be short enough that the fastest fuel at the strongest wind
  stays well under one cell per step. Near one cell per step the model saturates (`plausibility.md`:
  0.825 cells per step for grass at 12 m/s, with the probability cap at 0.95).

All cells advance together in this cellular model, so a step cannot last longer in forest than in
grass. Real time therefore has to come from the **probabilities**: at one step length, each fuel
class must spread at a realistic speed.

## Options for real time

**T1. Keep the 12-second grass scale.** Nothing changes. Rejected: forest stays wrong, and "in
3 hours" stays unsayable.

**T2. Fit the step length to observed fires.** Take the FIRMS detection times of one or two Bulgarian
fires and choose the step length that matches. Rejected as the main method: one or two fires give one
or two numbers. Fitting to Кресна would also use up A2, which is then no longer an independent test.

**T3. Calibrate the model to published rate-of-spread models (recommended).** Fix the step length per
metre of cell. Fit, per fuel class, `base_ignition` and a wind coefficient, then one
`slope_coefficient` for the whole model. The goal: the model's head-fire speed over a stated range
of wind and slope matches a published surface-fire model for that fuel, within a stated bound.

- **Shrub, forest and cropland:** Rothermel's surface fire spread model (Rothermel, 1972, USDA Forest
  Service Research Paper INT-115) with the standard fuel models of Scott and Burgan (2005, USDA
  RMRS-GTR-153). Both are US Government works, so their equations and tables may be used and cited.
- **Grass:** Cheney, Gould and Catchpole (1998), already used by ADR-0023, with Rothermel as a cross-check.
- **No fitting to real fires.** Кресна (A2) and any second fire (A4) are used only to *test* the
  calibrated model, never to fit it.

**T4. Replace the cellular model with a deterministic spread solver.** Rothermel rates of spread with
a perimeter or travel-time solver: FARSITE grows a vector perimeter with Huygens-style elliptical
wavelets, and FlamMap's growth mode uses minimum travel time. Random perturbations would make the
ensemble. It is the most standard physics, but it rewrites the engine, its CUDA kernels and their
equivalence tests six weeks before the feature freeze. It goes in the report as future work.

## Decision (proposed)

### 1. Real time: option T3

1. **The step length is set per metre of cell.** The config holds `step_s_per_m`, and a run's step
   is `time_step_s = step_s_per_m × cell_size_m`. On flat ground a front that moves one cell per step
   covers twice the distance on a 60 m grid as on a 30 m grid. Scaling the step with the cell keeps
   the speed in metres per minute the same on both. A1 chooses `step_s_per_m` so that grass at the top
   of the calibrated wind range (item 4) moves at most 0.8 cells per step, below saturation. With the
   grass rates in `plausibility.md`, this gives about 8 s on a 30 m grid. The value and its reason go
   into `spread-model.md`. Known side effect: `burn_steps` (how long a cell burns) also scales with
   the cell size. It is not calibrated, and this is stated as a limitation.
2. **Each fuel class names its reference model** in `config/spread_model.yaml`. The candidates below
   are decided in A1, with the reason for each:

   | Class | Candidate reference model |
   |---|---|
   | grass | Cheney 1998, and Scott & Burgan GR2 |
   | shrub | Scott & Burgan SH2 |
   | forest | Scott & Burgan TL3 or TU1, the timber litter or understory type closest to Bulgarian oak and pine stands |
   | cropland_low | Scott & Burgan GR1 |

3. **One wind reference: the 10 m open wind.** Requests, wind series, ERA5 and weather forecasts all
   give wind at 10 m. The calibration converts it for each target model:
   - **Cheney 1998** takes the 10 m open wind directly.
   - **Rothermel** takes the midflame wind. A1 converts in two steps: 10 m to 20 ft (6.1 m) wind
     (divided by 1.15), then 20 ft to midflame with the wind adjustment factor of Andrews (2012, USDA
     RMRS-GTR-266) for each class. That factor is unsheltered for grass, shrub and cropland, and
     sheltered by the canopy for forest.
   - **The wind coefficient becomes one per fuel class** (`wind_coefficient` moves into `fuel_classes`).
     A single coefficient cannot fit a sheltered forest floor and open grass at once.
4. **One stated fuel moisture scenario, and a stated domain.**
   - **Moisture:** Scott and Burgan's scenario D1L1, very dry: dead 1-h, 10-h and 100-h fuels at 3, 4
     and 5 %, live herbaceous 30 % (fully cured) and live woody 60 %. For Cheney: grass 100 % cured,
     dead fuel moisture equal to the 1-h value.
   - **`fuel_moisture_fraction` is not a moisture content.** It is a multiplier on probability. In
     model 0.4 it is fixed at 1.0, and its effect goes into each fitted `base_ignition`. The model
     then represents only the D1L1 day. Other moisture levels are a known limitation, and the app says
     so.
   - **Domain:** 10 m wind 0 to 15 m/s, slopes 0 to 30°. A run outside it, for example at 20 m/s, is
     not rejected: its result says `outside_calibrated_domain: true`, and the app shows the time as
     unreliable.
5. **The fit has a defined statistic and a pass criterion.**
   - **Statistic:** the median head-fire front, as in `plausibility.md`. It is the farthest cell along
     the wind axis with burn probability at least 0.5. The speed is measured between two step counts,
     after the start-up phase, on flat or uniformly sloped 30 m grids, with 200 members.
   - **Extinction:** members in which the fire dies out count as not burning. They lower the burn
     probability, so they already slow the median front. The fraction of members that died out is
     reported for every point in the sweep.
   - **Sweep points:** wind 0, 2, 4, 6, 9, 12 and 15 m/s; slope 0°, 10°, 20° and 30° uphill. Slope
     targets come from Rothermel's slope factor. For Cheney grass, the slope target is McArthur's rule
     that the rate doubles with every 10° of upslope.
   - **Pass:** for each class, the median absolute relative error across the sweep is at most 25 %,
     and no point is off by more than 50 %. Calm air (0 m/s) is reported but does not count, because
     the model is known to spread too much in calm air (`plausibility.md`).
   - **Grid check:** the same fit is checked again on a 60 m grid. It must pass the same bound.
   - **If a class fails,** A1 stops and brings the result to the maintainer before anything ships.
6. **The calibration is reproducible:** `scripts/data/calibrate_spread.py` runs the sweep on the GPU
   and writes `docs/model/calibration.md`. That page holds:
   - the target curves and the conversions used;
   - the fitted values;
   - the error at every point, and the extinction fractions;
   - the test that the CPU and CUDA engines still agree.

   The model version becomes `0.4-calibrated`.
7. **What the calibration does and does not show.** It shows that the model's speed matches published
   models for one dry day, within the bound. It is not validation against real fires: that is A2.
   The calibration errors are not an uncertainty on a real fire's arrival time. No text in the app,
   the report or the deck may present them as one.

### 2. Time and probability in the contracts

8. **The engine and the arrival raster stay in steps.** `arrival_time_mean.tif` does not change, so
   old runs stay readable. `run_manifest.json` gains `time_step_s` (number), `time_basis` (string,
   `"calibrated-0.4"`) and `outside_calibrated_domain` (boolean).
9. **Probability by a deadline: horizons.** The mean arrival time cannot say "probability that the
   fire is here within 3 hours". Take two members that reach a cell at hours 2 and 4: they have the
   same mean (3 h) and the same final probability as two members that both arrive at hour 3. But the
   fraction burned by hour 3 is 50 % in the first case and 100 % in the second.
   - **Request:** `horizons_min` is optional, a list of 1 to 6 integers, strictly increasing, each
     within the run's length.
   - **Engine output:** for each horizon, it writes `burn_probability_<minutes>min.tif`. This is the
     fraction of members in which the cell had ignited by that time. It is listed in the manifest's
     `outputs` together with its horizon. The cost is one counter per cell per horizon.
   - **Use:** B2's "settlements reached within N hours" reads these files. It never reads the mean
     arrival time. The mean arrival time is kept for display of a typical time only.
10. **The API reports time and accepts time.**
    - `GET /v1/runs/{id}` (for a succeeded run) and `GET /v1/runs/{id}/result` gain `time_step_s`,
      `time_basis` and `outside_calibrated_domain`. `/result` also lists the horizon files with their
      minutes.
    - `GET /v1/landscapes` gains `time_step_s` for each landscape, so a client can turn hours into
      steps before it submits.
    - `POST /v1/runs` accepts `horizon_min` as an alternative to `max_steps`, never both. The API
      converts it with the landscape's `time_step_s`, rounding up.
    - **ADR-0024's "the API stays in steps" stays true** for rasters and stored requests.
11. **Old runs and missing data.**
    - A run whose manifest has a model version below 0.4 is served with `time_step_s: 12` and
      `time_basis: "approximate-grass-12s"`, exactly as today.
    - A 0.4 or later run whose manifest lacks a valid `time_step_s` is served without any time fields,
      and the web app shows steps only. Nothing guesses a time.
12. **The web app shows hours and minutes** from the run's own `time_step_s`, always with "≈" and a
    link to `calibration.md`. ADR-0023's constant `TIME_STEP_S = 12` and its test are removed. Web and
    API ship in the same release. `index.html` is served with `no-cache`, so a reload picks up the new
    app. A tab left open from before the release can still show the old 12 s scale until it reloads.
    This is accepted as a short-lived risk.
13. **Step limits come from simulated time.**
    - **Engine:** the schema maximum of `max_steps` rises from 1,000 to 50,000. The operator cap stays
      the CLI flag `--max-steps` (default 1,000).
    - **API:** the cap becomes a time: 12 hours of simulated time, about 5,400 steps at an 8 s step.
      **This depends on a measurement in A1.** A 12-hour, 500-member run on Кресна must finish within
      3 minutes on the GTX 1660. Today 2,000 members × 1,000 steps take about 52 s there, so the
      estimate is about 70 s. If it is slower, the cap becomes 6 hours, and the maintainer is told.
    - **A2:** runs through the engine CLI with a raised `--max-steps` (item 18).

### 3. Wind that changes over time

14. **The request accepts either `wind`, as today, or `wind_series`, never both.**

    ```json
    "wind_series": [
      { "from_min": 0,   "speed_ms": 6.0, "toward_deg": 225.0 },
      { "from_min": 120, "speed_ms": 9.0, "toward_deg": 90.0 }
    ]
    ```

    Rules:
    - `from_min` is an integer number of minutes.
    - The first entry has `from_min` 0, the values strictly increase, and every value is less than
      the run's length in minutes.
    - Speed and direction follow the same rules as `wind`.
    - Each entry holds until the next one.
    - The engine accepts 1 to 168 entries, which is hourly for a week. The API accepts 1 to 48.
15. **The engine applies the series step by step.**
    - **Which entry applies:** at step `t`, it is the last one whose `from_min × 60 ≤ (t − 1) ×
      time_step_s`.
    - **One-entry test:** a series with one entry gives the same `burn_probability.tif` and
      `arrival_time_mean.tif`, byte for byte on the same device, as the same `wind` object. The
      manifest differs, because it echoes the request.
    - **CPU and CUDA** stay within the equivalence tolerance, with a test for a direction change.
16. **API:** `POST /v1/runs` accepts `wind_series` under the same rules.
    - The idempotency key covers it.
    - `GET /v1/runs/{id}` returns it in `request`. That `request` holds exactly one of `wind` and
      `wind_series`, so clients that read `request.wind` must handle its absence. `docs/api.md` says so.
    - **Errors use the existing stable codes:**
      - `422 invalid_request` for a malformed series: wrong type, unsorted, a first entry that is not
        0, an entry past the run's end, or both `wind` and `wind_series`.
      - `422 limit_exceeded` for more than 48 entries or a speed above 30 m/s.
17. **Map:** a small editor for up to six wind changes. A2 sends the full ERA5 series through the
    engine CLI.

### 4. Back-test rules for A2

18. **The protocol is frozen before any scoring run.** A2 first commits a pre-registration,
    `docs/model/backtest-v2-plan.md`, and merges it. The pre-registration holds:
    - the window: the first 48 hours after the first satellite detection;
    - the inputs;
    - the scores and thresholds;
    - the model version.

    The runs come after, in a separate commit, as for back-test v1. The model is calibrated (items
    1–7) before A2, and nothing is refitted after it.
19. **Inputs, kept apart from the scoring data.**
    - **Ignition and time zero:** the earliest VIIRS overpass that detects the fire. Those detections
      are input only, and they are never scored. They mark a satellite overpass, not the real ignition
      time or point, and the plan says so.
    - **Wind:** ERA5 hourly 10 m wind from the Open-Meteo archive (source D4), 48 entries. ERA5 cells
      are about 25 km across, much coarser than the gorge; this is stated as a limitation.
    - **Fuels:** pre-fire land cover. The current Кресна fuel layer uses the 2019 epoch of the
      Copernicus land cover (source D2), which is after the fire and may show the burn scar. A2 rebuilds
      it from the same product's 2016 epoch, with the same licence and the same class table. If that
      is not possible, every result is labelled "fuels after the fire".
20. **Scores, with the uncertainty of the observations.**
    - **Timing:** for every later overpass, the share of detections that fall inside the area the
      model has burned by that time with probability at least 0.5. The scoring grid is VIIRS's 375 m
      pixel, not the 30 m model grid. The time is the overpass time. The gap to the previous overpass
      is reported as the timing uncertainty of each score.
    - **Shape:** the Jaccard index against the Sentinel-2 scar (D5) at 48 hours and at the end, as in
      v1.
    - **Reporting:** every run is reported, including the worst.

## Consequences

- **Good:**
  - "The fire reaches X within about 3 hours, with probability P" becomes a statement with a
    published basis for the speed, and a defined way to compute P (the horizons).
  - A2 can test timing as well as shape, with rules fixed before the result is known.
  - The wind series makes real weather usable, for example an ERA5 or forecast series.
- **Cost:**
  - A1 is 8 points and A3 is 8 points (Linear). The horizon outputs and the per-class wind
    coefficients add about 2 points to A1.
  - The calibration sweep needs a GPU machine for a few hours. The laptop must be on mains power, or
    the homelab GPU is used.
- **Risk:**
  - The cellular model may fail the bound for some fuel. Then A1 stops and the maintainer decides.
    The fallback is to ship time only for the classes that pass.
  - Results of the demo landscapes change. The report and the deck are updated in Phase D (WIL-165).
  - Longer API runs use more GPU time per request. The 12-hour cap depends on A1's measurement.
- **Compatibility and rollout:**
  - **Versions:** requests that use `wind_series`, `horizons_min` or more than 1,000 steps are
    request `schema_version: 2`. The config becomes `schema_version: 2` (`step_s_per_m`, wind
    coefficient per class). The new engine accepts request versions 1 and 2. Version 1 requests give
    the same rasters as before, except where the new calibration changes the numbers. Config files
    are deployed with the engine image, never on their own.
  - **Old workers:** an old worker would claim a version 2 run and fail it with `invalid_request`.
    A `model_version` bump cannot prevent that. Rollout order:
    1. **A small release first:** runs store `request_schema` (default 1). Workers register the
       highest request version they accept (column `request_schema_max` in `worker_registry`; NULL
       means 1). The claim query takes only runs that the worker can run.
    2. **All workers are updated to that release.** The cluster page shows each worker's version.
    3. **The version 2 engine and API ship.** The API accepts version 2 inputs only while every worker
       seen in the last 45 seconds reports `request_schema_max` of 2 or more. Otherwise it answers
       `503 feature_unavailable`.
  - **Database:** only additive migrations. Old stored runs are served with the old basis.

## What the maintainer is asked to accept

1. **T3 for real time:** calibrate to published models for one stated dry day, and test against real
   fires without fitting to them.
2. **The contract changes:**
   - the step per metre of cell, and one wind coefficient per fuel class (config version 2);
   - `time_step_s`, `time_basis` and `outside_calibrated_domain` in the manifest and the API;
   - probability-by-horizon outputs;
   - `wind_series`;
   - `horizon_min` in `POST /v1/runs`;
   - request version 2, with the rollout order above.
3. **Step limits from simulated time:** the API cap becomes 12 hours of simulated time (or 6, if A1's
   measurement is too slow), and the engine's schema maximum becomes 50,000 steps.
4. **The A2 back-test rules** in section 4.

### What changed since the version accepted on 10 December

- **`max_steps` no longer stays at 1,000.** At the calibrated step, 1,000 steps are about 2 hours.
  That cannot answer "within 3 hours", and it cannot replay Кресна.
- **New:** probability-by-horizon outputs. Without them, "probability within 3 hours" cannot be
  computed.
- **New:** one wind reference (10 m), one wind coefficient per fuel class, a stated moisture
  scenario, a domain and a pass bound.
- **New:** the step scales with the cell size.
- **New:** the A2 rules and the worker rollout order.
- **Removed:** the claim that forest is off by "two orders of magnitude", which the data does not
  support.

When accepted, this file's status line changes to "Accepted on <date>", and A1 and A3 start on
22 December.
