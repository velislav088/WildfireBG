# ADR-0029: Real time per step, and wind that changes over time

- **Status:** Accepted on 10 December 2026 by the maintainer (WIL-153), after three Codex reviews on
  PR #209. He had accepted the first version that morning, before the reviews; the reviews changed
  what he accepted, so the revised version went back to him. The changes are listed at the end.
  **Amendment 1** (burn duration fitted per fuel class, at the end) is proposed: the maintainer
  approved the change on 10 December (WIL-154) and accepts its text on WIL-153. **Amendment 2**
  (slope coefficient per fuel class, after it) is proposed the same way: approved on 10 December,
  text accepted on WIL-153.
- **Date:** 2026-12-10
- **Deciders:** velislav088 accepts or rejects. Prepared by Claude Code.
- **Amends:** ADR-0023 (the approximate 12-second scale) and ADR-0024 (the API stays in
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
  0.5, `validation.md`). The ignition and the wind were guesses too. So this run cannot separate a
  timing error from a wrong ignition or wind, and it gives no number for the forest error. What
  stands is simpler: the grass scale was never checked for forest.
- **The ignition probabilities are not fitted to any spread rate.** `base_ignition`, `wind_coefficient`
  and `slope_coefficient` are provisional (`config/spread_model.yaml`, model 0.3-provisional).
- **Wind is one constant.** The real Кресна fire's wind turned, and on 26 August it turned the fire
  toward firefighters (`validation.md`). The engine cannot represent that, and Phase A's back-test
  (A2) needs hourly ERA5 wind.
- **The front moves at most one cell per step.** Each step, a burning cell can ignite only its eight
  neighbours. So, at a given step length, there is a top speed the model cannot exceed, and near it
  the response to more wind or slope flattens. (`plausibility.md` measured 0.825 cells per step for
  grass at 12 m/s; the largest ignition probability there was about 0.31, so the cap of 0.95 did not
  act.) A shorter step raises the top speed but needs more steps for the same hours.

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
metre of cell. Fit, per fuel class, `base_ignition`, a wind coefficient and, since Amendment 1,
`burn_steps`, then one `slope_coefficient` for the whole model (since Amendment 2, one per class,
fitted with the others). The goal: the model's head-fire speed over a stated range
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

1. **The step length is set per metre of cell, and it fixes a speed cutoff.** The config holds
   `step_s_per_m`, and a run's step is `time_step_s = step_s_per_m × cell_size_m`. On flat ground a
   front that moves one cell per step covers twice the distance on a 60 m grid as on a 30 m grid.
   Scaling the step with the cell keeps the speed in metres per minute the same on both.
   - **The value:** `step_s_per_m = 0.2`, so 6 s on a 30 m grid. The geometric ceiling at that step
     is one cell per step: 300 m/min along a grid axis and about 424 m/min on a diagonal. Near the
     ceiling, more wind or slope barely speeds the model up. So the calibration uses a lower
     **cutoff of 0.8 cells per step, 240 m/min** on any grid. It is chosen so that the fastest flat-ground target, grass
     at 12 m/s, fits under it: Cheney's model at the moisture of item 4 gives 235 m/min there.
   - **Faster spread is outside the calibration.** Grass running upslope in strong wind can reach
     several times 240 m/min in the published models. The model cannot follow it faithfully at this
     step; that would need a step under 2 s and four times the steps. Those sweep points are reported
     as "above the cutoff", are not fitted, and lie outside the calibrated domain (item 4). The app and the
     report say that very fast grass fires on slopes are under-predicted.
   - **Steps this needs:** 12 hours are 7,200 steps, and 48 hours are 28,800 steps.
   - **Burn duration:** a cell burns for `burn_steps` steps, so for `burn_steps × time_step_s` seconds,
     which grows with the cell size. Amendment 1 fits `burn_steps` per class and explains why this
     growth is intended.

   The value and its reason go into `spread-model.md`.
2. **Each fuel class names its reference model** in `config/spread_model.yaml`. Decided in A1
   (Amendment 1 gives the reasons):

   | Class | Reference model |
   |---|---|
   | grass | Cheney 1998; Scott & Burgan GR2 is reported as a cross-check, not fitted |
   | shrub | Scott & Burgan SH2 |
   | forest | Scott & Burgan TU1, under the reference stand of item 3 (sheltered) |
   | cropland_low | Scott & Burgan GR1 |

3. **One wind reference: the 10 m open wind.** Requests, wind series, ERA5 and weather forecasts all
   give wind at 10 m. The calibration converts it for each target model:
   - **Cheney 1998** takes the 10 m open wind directly.
   - **Rothermel** takes the midflame wind. A1 converts in two steps: 10 m to 20 ft (6.1 m) wind
     (divided by 1.15), then 20 ft to midflame with the wind adjustment factor of Andrews (2012, USDA
     RMRS-GTR-266) for each class. The 1.15 is the conversion BehavePlus uses (Turner and Lawson, as
     cited by Andrews). The factor is unsheltered for grass, shrub and cropland. For forest it is
     sheltered, and it depends on the stand. The landscape has no canopy data, so A1 assumes one
     **reference stand**, stated in `calibration.md`: canopy height 15 m, cover 50 %, crown ratio 0.4.
     Andrews' sheltered factor expects free wind 20 ft above the canopy. The converted 10 m open wind
     stands in for it. That understates the wind above a tall canopy, and this is stated as a
     limitation.
   - **The wind coefficient becomes one per fuel class** (`wind_coefficient` moves into `fuel_classes`).
     A single coefficient cannot fit a sheltered forest floor and open grass at once. Amendment 2 does
     the same for the slope coefficient.
4. **One stated fuel moisture scenario, and a stated domain.**
   - **Moisture:** Scott and Burgan's scenario D1L1, very dry: dead 1-h, 10-h and 100-h fuels at 3, 4
     and 5 %, live herbaceous 30 % (fully cured) and live woody 60 %. For Cheney: grass 100 % cured,
     dead fuel moisture equal to the 1-h value.
   - **`fuel_moisture_fraction` is not a moisture content.** It is a multiplier on probability. In
     model 0.4 it is fixed at 1.0, and its effect goes into each fitted `base_ignition`. The model
     then represents only the D1L1 day. Other moisture levels are a known limitation, and the app says
     so.
   - **Domain:** the sweep points of item 5 that pass. That is 10 m wind from 2 to 12 m/s, slopes from
     0 to 20°, cell sizes of 30 or 60 m, and only speeds under the cutoff of item 1. Calm air is
     outside it, because the model spreads too much in calm air (`plausibility.md`).
   - **The flag:** a run is not rejected outside the domain. Its result says
     `outside_calibrated_domain: true` when the wind, or any entry of its wind series, is below 2 or
     above 12 m/s, or the cell size is not 30 or 60 m. The app then shows the time as unreliable.
   - **Slope is not flagged per run:** the engine cannot tell cheaply which cells ran beyond the sweep.
     Instead, `calibration.md` publishes, for each landscape, the share of burnable cells steeper than
     20°, and the app's method page states it.
5. **The fit has a defined statistic and a pass criterion.**
   - **Statistic:** the median head-fire front, as in `plausibility.md`. It is the farthest cell along
     the wind axis with burn probability at least 0.5. The speed is measured between two step counts,
     after the start-up phase, on flat or uniformly sloped 30 m grids, with 200 members.
   - **Extinction:** the statistic uses the burn probability as the engine defines it. A cell that a
     member ignited before its fire died out counts as burned in that member; a cell it never reached
     counts as 0. So members that die early lower the probability ahead of the front, and slow the
     median front. The fraction of members that died out is reported for every point in the sweep.
   - **Sweep points:** wind 2, 4, 6, 9 and 12 m/s; slope 0°, 10° and 20° uphill. Calm air (0 m/s) and
     15 m/s are run and reported, but they are outside the domain and do not count. Slope targets come
     from Rothermel's slope factor. For Cheney grass, the slope target uses McArthur's rule that the
     rate doubles with every 10° of upslope, as given by Noble, Bary and Gill (1980). Applied to Cheney
     it is an extrapolation, and `calibration.md` says so.
   - **Pass:** for each class, over the points under the cutoff, the median absolute relative error
     is at most 25 %, and no point is off by more than 50 %. Points above the cutoff are listed with
     their target, and they do not count.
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
   old runs stay readable. `run_manifest.json` gains `model_version` (from the config),
   `time_step_s` (number), `time_basis` (string, `"calibrated-0.4"`) and
   `outside_calibrated_domain` (boolean). Today's manifests have no `model_version`, which is how
   old runs are recognised (item 11).
9. **Probability by a deadline: horizons.** The mean arrival time cannot say "probability that the
   fire is here within 3 hours". Take two members that reach a cell at hours 2 and 4: they have the
   same mean (3 h) and the same final probability as two members that both arrive at hour 3. But the
   fraction burned by hour 3 is 50 % in the first case and 100 % in the second.
   - **Request:** `horizons_min` is optional, a list of 1 to 6 integers, strictly increasing, each
     within the run's length.
   - **Engine output:** for each horizon, it writes `burn_probability_<minutes>min.tif`. This is the
     fraction of members in which the cell ignited at a step `t` with `t × time_step_s ≤ minutes × 60`.
     So rounding the run's length up never counts an arrival after the deadline. The cost is one
     counter per cell per horizon.
   - **Manifest:** `outputs` stays a list of file names, so existing readers keep working. A new key,
     `horizons`, lists `{ "minutes": 180, "file": "burn_probability_180min.tif" }` for each horizon.
   - **Worker and storage:** the worker reads the files named in `horizons`, in addition to its fixed
     allowlist, and stores them in the existing run output table under their file names. If the
     request asked for a horizon and its file is missing or too large, the run fails with
     `engine_error`, as a missing fixed output does today.
   - **Download:** `GET /v1/runs/{id}/outputs/burn_probability_<minutes>min.tif`, served like the
     existing outputs, with `404` for a horizon the run did not ask for.
   - **Use:** B2's "settlements reached within N hours" reads these files. It never reads the mean
     arrival time. The mean arrival time is kept for display of a typical time only.
10. **The API reports time and accepts time.**
    - `GET /v1/runs/{id}` (for a succeeded run) and `GET /v1/runs/{id}/result` gain `time_step_s`,
      `time_basis` and `outside_calibrated_domain`. `/result` also lists the horizon files with their
      minutes.
    - `GET /v1/landscapes` gains `time_step_s` for each landscape, so a client can turn hours into
      steps before it submits.
    - `POST /v1/runs` accepts `horizon_min` (an integer, 1 to 720) as an alternative to `max_steps`,
      never both. The submitted request is stored as sent, with `horizon_min`, so idempotent replays
      compare the same thing even when a landscape is offline. The engine request gets
      `max_steps = ceil(horizon_min × 60 / time_step_s)`. The 12-hour cap is checked on `horizon_min`
      (at most 720). A client that sends `max_steps` is capped at `ceil(720 × 60 / time_step_s)`.
    - **ADR-0024's "the API stays in steps" stays true** for rasters and the engine.
11. **Old runs and missing data.**
    - A run whose manifest has no `model_version` was made before this ADR. It is served with
      `time_step_s: 12` and `time_basis: "approximate-grass-12s"`, exactly as today.
    - A run whose manifest has a `model_version` but lacks a valid `time_step_s` is served without any
      time fields, and the web app shows steps only. Nothing guesses a time.
12. **The web app shows hours and minutes** from the run's own `time_step_s`, always with "≈" and a
    link to `calibration.md`. ADR-0023's constant `TIME_STEP_S = 12` and its test are removed. Web and
    API ship in the same release. `index.html` is served with `no-cache`, so a reload picks up the new
    app. A tab left open from before the release can still show the old 12 s scale until it reloads.
    This is accepted as a short-lived risk.
13. **Step limits come from simulated time, and every layer agrees on them.**
    - **Engine:** the schema maximum of `max_steps` rises from 1,000 to 50,000. The operator cap stays
      the CLI flag `--max-steps` (default 1,000).
    - **API and worker:** the cap is 12 hours of simulated time, 7,200 steps at 6 s. The worker passes
      `--max-steps` equal to the API's cap. The engine timeout (`WILDFIRE_ENGINE_TIMEOUT_S`, 120 s
      today) is set from A1's measurement, with a margin of two.
    - **Only GPU workers take runs over 1,000 steps.** Workers register their device. The claim query
      skips such runs for a CPU worker, so a long run never lands on the CPU.
    - **The measurement that decides the cap (A1):** compute time alone, on the slowest GPU worker (the
      GTX 1660), for Кресна at the API's maximum of 2,000 members and 12 hours. **The rule:** the
      engine timeout is twice the measured time, and it may be at most 5 minutes. So the run must
      finish in 150 s or less. There is no reliable
      estimate yet. The failover test's 52 s for 2,000 members × 1,000 steps is mostly lease waiting;
      the computation inside it was about 8 s. If 12 hours does not pass the rule, the same rule is
      applied to 6 hours. If 6 hours does not pass either, the maintainer decides.
    - **A2:** runs through the engine CLI with `--max-steps` raised to 28,800 (item 18).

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
    - A series whose entries fall outside the domain's wind range sets `outside_calibrated_domain`.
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
    - **Wind:** ERA5 hourly 10 m wind from the Open-Meteo archive (source D4), requested in m/s and
      UTC. Open-Meteo gives the direction the wind blows **from**; the engine takes the direction it
      blows **toward**, so 180° is added (modulo 360). Each hourly value becomes one series entry: the
      hour that contains time zero is entry 0, and each later hour starts at its offset in minutes
      from time zero. That gives 48 or 49 entries. ERA5 cells are about 25 km across, much coarser than
      the gorge; this is stated as a limitation.
    - **Fuels:** pre-fire land cover. The current Кресна fuel layer uses the 2019 epoch of the
      Copernicus land cover (source D2), which is after the fire and may show the burn scar. A2 rebuilds
      it from the same product's 2016 epoch, with the same licence and the same class table. If that
      is not possible, every result is labelled "fuels after the fire".
20. **Scores, with the uncertainty of the observations.**
    - **Footprints, not points:** each FIRMS detection is scored as a rectangle centred on it, of its
      own `scan` × `track` size in kilometres. 375 m is the size only at nadir, and pixels grow toward
      the edge of the swath.
    - **Timing:** for every later overpass inside the window, the model's state is taken at the step
      nearest the overpass time. A detection is a hit when its footprint overlaps the area burned by
      then with probability at least 0.5. The score is hits divided by detections. The gap to the
      previous overpass whose swath covered that place (VIIRS or MODIS) is reported as the timing
      uncertainty of that score.
    - **What is not scored:** pixels with no detection are not counted as misses. Smoke, cloud and a
      fire too weak to detect all hide a burning area, and FIRMS does not say which. The plan reports
      the predicted area outside every footprint, but it does not score it.
    - **Shape:** the Jaccard index between the 48-hour prediction and the Sentinel-2 scar (D5). D5 is
      the final scar, from images of 22 August and 1 September. So this measures overlap with the
      eventual scar, not with the 48-hour fire, and the plan says so. There is no end-of-fire
      prediction.
    - **Reporting:** every run is reported, including the worst.
    - **The A2 brief (WIL-156) changes to match:** a 48-hour window, not 24 to 29 August.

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
    The fallback is to ship time only for the classes that pass. Amendment 1 removes the failure that
    the first feasibility check found.
  - Results of the demo landscapes change. The report and the deck are updated in Phase D (WIL-165).
  - Longer API runs use more GPU time per request. The 12-hour cap depends on A1's measurement.
  - **The speed cutoff (item 1):** grass running fast up a slope in strong wind is under-predicted. This
    is a property of a cellular model at this step, and the app and report say so.
- **Compatibility and rollout:**
  - **Versions:** requests that use `wind_series`, `horizons_min` or more than 1,000 steps are
    request `schema_version: 2`. The config becomes `schema_version: 2` (`step_s_per_m`, wind
    coefficient per class, and since Amendment 2 slope coefficient per class). The new engine accepts request versions 1 and 2. Version 1 requests give
    the same rasters as before, except where the new calibration changes the numbers. Config files
    are deployed with the engine image, never on their own.
  - **Old workers and old models.** An old worker would claim a new run and fail it, and request
    versions alone cannot stop that. A `horizon_min` run converted with the 6 s step could even run,
    without error, on a worker that still has the old config. So the fence is the **model**, and the
    **database** enforces it, not worker code:
    1. **A small release first.**
       - Each run stores the `model_version` the API used to accept and convert it.
       - Each claim states the claiming worker's `model_version`.
       - A database trigger refuses any change of a run to `running` unless the two match. Workers on
         older code do not state a version, so the trigger refuses their claims too, even if they come
         back online after weeks or are rolled back.
    2. **All workers are updated** to that release. The cluster page shows each worker's version.
    3. **The 0.4 engine, config and API ship.** Workers still on 0.3 claim nothing new. A run queued
       for 0.3 before the switch stays claimable only by 0.3 workers. The release notes say to let the
       queue drain first.
    4. **No run waits forever.** Today nothing expires a queued run. So:
       - **At submission:** the API refuses a run with `503 service_unavailable` if no worker seen in
         the last 45 seconds could take it. That means its model version, and a GPU for runs over
         1,000 steps.
       - **In the queue:** a run that nobody has claimed for 30 minutes fails with `service_unavailable`
         and the message "no worker could take this run".
       - **The claim query** filters by model version and device before it picks the oldest run, so a
         run that one worker cannot take never blocks the others.
       - **Implementation note (A1, 10 December).** The API applies the 30 minutes when it next
         looks at the run: a status request for it, or any submission. A worker that comes back
         before that may still take the run, and then computes it. Workers do not apply the
         deadline, so it is set in one place. This does not change the decision: no run waits
         for ever, and nobody waiting sees a run stay queued past 30 minutes.
  - **Database:** only additive migrations. Old stored runs are served with the old basis.

## What the maintainer is asked to accept

1. **T3 for real time:** calibrate to published models for one stated dry day, and test against real
   fires without fitting to them. A step of 6 s on a 30 m grid, with a speed cutoff of 240 m/min; faster
   spread is outside the calibrated domain.
2. **The contract changes:**
   - the step per metre of cell, and one wind coefficient per fuel class (config version 2);
   - `time_step_s`, `time_basis` and `outside_calibrated_domain` in the manifest and the API;
   - probability-by-horizon outputs;
   - `wind_series`;
   - `horizon_min` in `POST /v1/runs`;
   - request version 2, with the rollout order above.
3. **Step limits from simulated time:** the API cap becomes 12 hours of simulated time, 7,200 steps
   (or 6 hours, if A1's measurement is too slow). Long runs go to GPU workers only. The engine's
   schema maximum becomes 50,000 steps, and A2 uses 28,800.
4. **The rollout fence** in the database: a worker claims only runs for its own model version.
5. **The A2 back-test rules** in section 4, with a 48-hour window.

### What changed since the version accepted on 10 December

- **`max_steps` no longer stays at 1,000.** At the calibrated 6 s step, 1,000 steps are 100 minutes.
  That cannot answer "within 3 hours", and it cannot replay Кресна.
- **New:** a speed cutoff. Very fast grass fires on slopes are beyond the calibration at this step, and are
  marked as such instead of being fitted.
- **New:** probability-by-horizon outputs. Without them, "probability within 3 hours" cannot be
  computed.
- **New:** one wind reference (10 m), one wind coefficient per fuel class, a stated moisture
  scenario, a domain and a pass bound.
- **New:** the step scales with the cell size.
- **New:** the A2 rules (48-hour window, footprints, wind conversion) and the rollout fence.
- **Removed:** the claim that forest is off by "two orders of magnitude", which the data does not
  support.

Accepted on 10 December 2026. A1 (WIL-154) starts at once with the small release of the rollout
fence; A3 (WIL-155) follows.

## Amendment 1 (10 December 2026): burn duration fitted per fuel class

**Status:** proposed. The maintainer approved the change on WIL-154 on 10 December and accepts this
text on WIL-153. Nothing that depends on it ships before then.

### Why

Before the sweep, A1 measured how slowly the model can spread with today's `burn_steps`.
- **Setup:** flat ground, 30 m cells, 6 s steps, 200 members.
- **Steps of `base_ignition`:** 0.005 to 0.02 near the value below which the fire dies out in most
  members. There the median front of item 5 stops.
- **Wind:** calm air, and for grass and forest also `wind_coefficient × V` = 0.6.
- **Targets:** at 10 m wind of 2 to 12 m/s and moisture D1L1, computed with the equations and fuel
  tables of the BehavePlus engine (firelab/behave), with the wind conversion of item 3.

The table gives the slowest advancing spread observed. It is not a proven minimum.

| Class | `burn_steps` today | Slowest advancing spread observed | Target |
|---|---|---|---|
| cropland_low (GR1) | 2 | about 45 m/min (`base_ignition` 0.26, calm; 47 % of members had not reached 5 cells by the end of the 6-minute run) | 1.4 to 17 m/min |
| grass (Cheney) | 3 | about 30 m/min (0.14, calm; 48 % had not reached 5 cells by the end of the run) | 36 to 235 m/min |
| shrub (SH2) | 5 | about 81 m/min (0.08, calm; not sampled with wind) | 0.9 to 7.4 m/min |
| forest (TU1, sheltered) | 8 | about 32 m/min (0.035, `k` = 0.6) | 0.22 to 1.24 m/min |

- **Cropland, shrub and forest:** even the slowest observed spread is above the class's *fastest*
  target, by 2.7 to 25 times. So no fit of `base_ignition` and wind coefficient was found that could
  pass the bound of item 5.
- **Why:** a cell that ignites its neighbours for only a few steps either passes the fire on quickly or
  lets it die.
- **Grass:** the slowest observed spread is near the 2 m/s target, but only where about half the
  members had not reached 5 cells by the end of the run. There a change of 0.01 in `base_ignition` changes the speed almost four times, and wind
  of `k` = 0.6 more than quintuples it.

With longer `burn_steps` the model spreads at about 6 × `base_ignition` cells per step on flat ground
without wind, in the low-probability range sampled, and the fire survives. With `burn_steps` 1,000 and `base_ignition` 0.0005 it spread at
0.9 m/min, and 97.5 % of members reached 5 cells. A first shrub run with `burn_steps` 1,500, before any
fitting, gave 1.8 to 10 m/min against targets of 0.9 to 7.4 m/min.

### Decision

1. **`burn_steps` is fitted per class,** together with `base_ignition` and the wind coefficient.
   - **Physical reading:** on a grid of 30 m cells, a cell must keep burning while the real front
     crosses it, so a cell's burn time is the time the front takes to cross it. It is no longer the
     flame residence time of the fuel.
   - **Floor:** the crossing time at the class's slowest target in the domain. In steps it is
     `60 / (v × step_s_per_m)`, with `v` that target in m/min. It is the same on every grid, so the
     60 m check of item 5 still applies.
   - **Fit, in this order, with nothing reconsidered afterwards:**
     1. For each class, try `burn_steps` of 1, 2, 4, 8 and 16 times the floor. For each value, fit
        `base_ignition` and the wind coefficient to the class's counted flat points. Check them with
        the engine on those points on the 30 m grid. Keep the smallest `burn_steps` that passes the
        bound. The smallest, because every burning cell costs work in every step.
     2. With every class's three values fixed, fit the one `slope_coefficient` to all classes' counted
        slope points. *(Replaced by Amendment 2: the slope coefficient is fitted per class in step 1.)*
     3. Run the final check with the engine on every point, on the 30 m and the 60 m grid. It alone
        decides pass or fail. A class that fails stops A1, as item 5 says. No other `burn_steps` is
        tried after the slope fit.
   - **Details:** search bounds, the objective (least squares in log speed; Amendment 2 changes it), seeds (one for fitting,
     another for checking) and measurement windows are fixed in `scripts/data/calibrate_spread.py`
     and stated in `calibration.md`.
   - **Limit:** the config's limit of 100,000 steps stays.
2. **Burn time grows with the cell size, by design.** It is `burn_steps × step_s_per_m × cell_size_m`
   seconds, as the crossing time is. Item 1's old remark that this was an uncalibrated side effect is
   replaced.
3. **Reference models, decided in A1:**
   - **Grass:** Cheney 1998, as already used (ADR-0023). GR2 is reported beside it as a cross-check,
     and it is not fitted.
   - **Shrub:** SH2, moderate load dry-climate shrub. **Cropland:** GR1, short sparse dry-climate
     grass, for stubble and low crops.
   - **Forest:** TU1, a low load timber understory of grass and shrub, under the sheltered reference
     stand of item 3. TU1 assumes grass and shrub under the trees, which fits open, dry oak and pine
     stands; TL3 assumes a closed conifer litter bed. Which of the two is closer to Bulgarian stands has
     not been measured, and `calibration.md` states that. Both are surface fires, and TU1 at 0.22 to
     1.24 m/min is the faster (TL3: 0.13 to 0.61 m/min).
4. **Unchanged:** the step, the cutoff, the domain, the sweep points, the statistic, the pass bound
   and the rule that A1 stops if a class fails.

### Consequences

- **Forest fires barely move.** TU1 under the reference stand, on flat ground, gives 13 to 75 m per
  hour on a very dry day.
  - **Faster real forest fires:** some spread as crown fires, which the model does not have. Others
    are surface fires in heavier litter, other fuel structures or less shelter. Scott and Burgan have
    other forest fuel models for those.
  - **So:** a fast forest fire that the model misses is not automatically a crown-fire limitation.
    The reference fuel or the stand may be wrong.
  - **A2:** the back-test rules do not change. A2 tests whether forest spread at Кресна is
    under-predicted, and the report says which explanation the evidence supports.
- **Runs cost more.** A burning cell is processed in every step until it burns out, so long
  `burn_steps` means more cells to process per step. For grass, the estimate is about ten times more
  work per step. Memory does not grow: the state word and the frontier lists already have room for
  every cell. A1's GTX 1660 measurement decides between the 12-hour and the 6-hour cap, as item 3 of
  "What the maintainer is asked to accept" already provides. If even 6 hours breaks the timeout rule,
  A1 stops and brings the numbers to the maintainer.
- **`burn_steps` changes meaning** in `spread-model.md` and the config. It becomes how long a cell
  can still ignite its neighbours, not how long the fuel flames. It is a fitted window, so it is not the
  crossing time under every condition. A forest cell's window is at least about 138 minutes on a 30 m grid (the floor), but
  at 12 m/s the front crosses the cell in about 24.
- **Long windows act beyond uniform fuel and steady wind.**
  - **Wind changes (A3):** a cell that ignited hours ago is still a source when the wind turns, so a
    turned wind can light cells far behind the front.
  - **Fuel boundaries:** the window belongs to the source cell, while the ignition probability
    belongs to the target. A neighbour ignites within the window with probability
    `1 − (1 − p_target)^(burn_steps_source − 1)`. So a grass cell, with a short window, may fail to
    light forest, which has a small `p`. Surrounded by long-lived forest sources, forest spreads
    reliably.
  - **Checks:**
    - A1 adds a fuel-boundary check to `calibration.md`: for grass to forest, forest to grass, grass to
      shrub and shrub to forest, the share of members whose fire crosses a straight boundary, and the
      speed after it.
    - A3 adds a wind-change check.
  - **Until those checks exist,** the calibration claims speed only on uniform fuel in steady wind, and
    the app and the report say so.
- **Earlier text:** the version of 10 December removed a claim that forest was off by "two orders of
  magnitude", because no data supported it. The feasibility check above now measures that gap: a
  slowest observed spread of about 32 m/min against targets of 0.22 to 1.24 m/min.

## Amendment 2 (11 December 2026): slope coefficient per fuel class

**Status:** proposed. The maintainer approved the change on 10 December, after the calibration run
below, and accepts this text on WIL-153. Nothing that depends on it ships before then.

### Why

A1's calibration ran on 10 December on the homelab GTX 1660, under Amendment 1.
- **Flat ground:** every class passed step 1 of Amendment 1 with `burn_steps` at 4 times its floor:
  grass 36, cropland 848, shrub 1,340, forest 5,528.
- **Final check:** three classes failed, all on slope points. The fitted `slope_coefficient`, one for
  all classes, was 1.5.

| Class | Median / worst error, 30 m | Worst point |
|---|---|---|
| grass | 25 % / 55 % | 20°, 2 m/s: model 66, target 146 m/min |
| shrub | 16 % / 84 % | 20°, 12 m/s: model 15.2, target 8.2 m/min |
| forest | 10 % / 42 % (passes) | 20°, 12 m/s: model 2.25, target 1.58 m/min |
| cropland_low | 20 % / 82 % | 20°, 12 m/s: model 34.3, target 18.8 m/min |

The 60 m grid gave the same within one point.

**Why one value cannot fit:**
- **Grass:** its slope target follows McArthur's rule (item 5): the speed doubles with every 10° at
  any wind.
- **Shrub, forest and cropland:** Rothermel adds slope as a fixed amount of speed, `R0 × φs`. That
  amount is large next to the flat speed in light wind and small in strong wind. SH2 at 20° is 1.9
  times its flat speed at 2 m/s, but 1.1 times at 12 m/s.
- **The model:** slope multiplies a neighbour's ignition probability by `exp(slope_coefficient × tan s)`,
  so it changes the speed by a similar factor at every wind. Grass needs a large coefficient, and the
  other classes a small one.

**What was tried before this text,** using the speed tables measured in that run:
1. **A coefficient per class, fitted alone,** with Amendment 1's `base_ignition` and wind coefficient
   kept. Checked with the engine, grass passed. Shrub, forest and cropland still failed, with worst
   errors of 57 %, 51 % and 69 %.
2. **All three values fitted together** on all of the class's counted points, by least squares: the
   table predicted cropland to miss the bound by 3 points (53 %).
3. **All three together, with the objective of decision 3:** predicted to pass. The engine check
   (checking seed, both grids) passed every class. The numbers are under Consequences.

### Decision

1. **`slope_coefficient` moves into each fuel class** in config schema 2, as `wind_coefficient` did.
   - **Rule:** the target cell's class gives it, like `base_ignition` and the wind coefficient.
   - **Schema 2:** a top-level `slope_coefficient` is an unknown key (exit 2). No schema 2 config has
     been deployed, so its shape can still change.
   - **Schema 1:** its single value is copied into every class, and its rasters stay byte-identical.
   - **Engine:** PR #213.
2. **Amendment 1's fit order becomes:**
   1. For each class, try `burn_steps` of 1, 2, 4, 8 and 16 times the floor. For each value, fit
      `base_ignition`, the wind coefficient and the slope coefficient together, to all of the class's
      counted points, flat and slope. Check them with the engine on those points on the 30 m grid.
      Keep the smallest `burn_steps` that passes the bound.
   2. Run the final check with the engine on every point, on the 30 m and the 60 m grid. It alone
      decides pass or fail. A class that fails stops A1, as item 5 says. No other `burn_steps` is
      tried after it.

   Amendment 1's step 2, one slope coefficient for all classes, is removed.
3. **The objective is the sum of the eighth powers of the log errors,** not of their squares.
   - **Why:** it comes close to minimising the worst point, and the worst point is the part of the
     bound that binds.
   - **Chosen after seeing the data:** it replaced least squares after the prediction above for
     cropland. `calibration.md` says so. The final check, with engine runs and a different seed from
     the fit, still decides alone.
4. **Search bounds:** wind coefficient 0 to 0.40, slope coefficient 0 to 8. A fitted value on a bound
   is flagged in `calibration.md`.
5. **Unchanged:** the targets, the sweep points, the domain, the pass bound, the ladder of
   `burn_steps` and the rule that A1 stops if a class fails.

### Consequences

**Engine check before this text** (10 December; `burn_steps` as above; engine runs with the checking
seed):

| Class | Slope coefficient | Median / worst, 30 m | Median / worst, 60 m |
|---|---|---|---|
| grass | 5.7 | 21 % / 27 % | 21 % / 27 % |
| shrub | 1.1 | 13 % / 37 % | 13 % / 37 % |
| forest | 1.9 | 13 % / 34 % | 13 % / 34 % |
| cropland_low | 1.4 | 20 % / 43 % | 20 % / 43 % |

The calibration itself runs again with the amended code. Its `calibration.md` decides, not this
table.

- **Remaining error:** on 20° slopes in 12 m/s wind the model is still too fast: shrub by 37 %,
  forest by 34 %, cropland by 43 %. A coefficient per class matches a class's light-wind and
  strong-wind slope points only on balance. `calibration.md` lists every point.
- **Grass rests on few slope points.** Only three of its slope points are under the cutoff of item 1:
  10° at 2 and 4 m/s, and 20° at 2 m/s. McArthur's rule is itself an extrapolation for Cheney's model
  (item 5).
- **Downhill is not calibrated, before or after this change.** Every slope point is a fire running
  uphill with the wind. A large coefficient also slows spread downhill. With grass's 5.7, a neighbour
  20° downhill gets 0.13 times the ignition probability of a level one; with the shared 1.5 it got
  0.58 times. `calibration.md` reports each class's speed down 10° and 20° slopes, with the wind,
  beside its flat speed. That is information, not counted, and the app's method page states that
  downhill spread is not calibrated.
- **No cost per step:** the slope factor is computed per neighbour as before. Only its coefficient
  now comes from a table of the target's class.
