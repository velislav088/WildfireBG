# Plausibility check: simulated rate of spread against a published model (T-040)

> **Model 0.3-provisional.** This page records model 0.3-provisional, now kept in
> `config/spread_model-0.3.yaml`; rerun it with that file. The live model is 0.4-calibrated
> (`config/spread_model.yaml`, [`calibration.md`](calibration.md)).

Linear WIL-71. A rough answer to "is the model's speed of spread realistic?", not a validation. No
parameter was changed. The numbers are in [`plausibility-results.json`](plausibility-results.json) and are
reproduced with `scripts/data/plausibility.py` (command at the end).

## What was measured

On a **flat, uniform** 301 × 301 landscape of 30 m cells (one fuel class at a time), ignition at the
centre, wind toward the east, 200 members, seed 42, CPU reference engine. For 40 and 80 steps the script
finds the **median front**: the farthest cell east of the ignition, within three rows of the wind axis,
with burn probability at least 0.5. The rate is (front at 80 steps − front at 40 steps) / 40 steps, so
the start-up phase is left out. Cells per step times 30 m gives metres per step.

**A step has no calibrated duration** ([spread model](spread-model.md)); `time_step_s` is an approximate
scale (12 since model 0.3-provisional, ADR-0023; it was 60 before) and no formula uses it. Metres per step
are therefore not a speed. Two views are given: the speed under the configured `time_step_s`, and the
**step duration each published rate would imply**. If one duration fits all wind speeds, the shape of the
model is consistent with the published one even though its absolute scale is not calibrated. ADR-0023 took
the median of those durations, 12 s, as the scale.

## The one published model that could be checked

**Cheney, Gould and Catchpole (1998), "Prediction of fire spread in grasslands", International Journal of
Wildland Fire 8(1): 1–13, doi 10.1071/WF9980001**, head fire in natural (undisturbed) Australian grassland.
Its coefficients were read from the CSIRO model page
(<https://research.csiro.au/spark/resources/model-library/csiro-grassland-models>, retrieved
10 November 2026), which combines its spread relation with the moisture and curing factors below:

- Wind speed U at 10 m in the open, **km/h**; the form is linear below 5 km/h and a power law above it
  (stated on the paper's abstract page, <https://www.publish.csiro.au/WF/WF9980001>). Head-fire rate
  `R = (0.054 + 0.269 U) φM φC` for U < 5 and `R = (1.4 + 0.838 (U − 5)^0.844) φM φC` for U ≥ 5, in km/h
  (coefficients for natural pasture as on the CSIRO page).
- `φM = exp(−0.108 M)` for dead fuel moisture M ≤ 12 %, with `M = 9.58 − 0.205 T + 0.138 RH` (McArthur,
  as on the CSIRO page). The CSIRO implementation attributes its curing factor `φC` to Cruz et al.
  (2015), rather than Cheney et al. (1998); it is about 1 for the fully cured grass assumed here.
- **Conditions I chose, because the paper's range is wide and the model has no weather:** air temperature
  30 °C, relative humidity 30 %, grass 100 % cured (M = 7.6 %, φM = 0.44, φC ≈ 1.0). A different choice moves
  every published number by a factor, not the shape.
- The paper's experiments were in open grassland in northern Australia (Annaburroo). Bulgarian grass is
  not the same fuel, and the model's wind has no stated height. This comparison is loose by construction.

## Result: grass (the only fuel with a verified published model)

| Wind, m/s (km/h) | Simulated, cells/step | Simulated, m/step | Published (Cheney et al., conditions above), m/min | Step duration that would match, s |
|------------------|----------------------|-------------------|----------------------------------------------------|----------------------------------|
| 0 (0) | 0.075 | 2.25 | 0.4 | 340 |
| 3 (10.8) | 0.250 | 7.5 | 37.5 | 12.0 |
| 6 (21.6) | 0.600 | 18.0 | 76.3 | 14.1 |
| 12 (43.2) | 0.825 | 24.75 | 143.7 | 10.3 |

What agrees and what does not:

- **The shape is plausible at moderate and strong wind.** From 3 to 12 m/s the implied step duration stays
  between about 10 and 14 s: one consistent duration reproduces the published speeds within roughly 40 %.
  The earlier value of 60 s (model 0.2-provisional) was **about 4 to 6 times too slow** against this grass
  model (published rate divided by the rate at 60 s: about 4.2 to 5.8 across these three winds). At 12 s
  the model's grass speed differs from the published one by 0, +18 and -14 % at 3, 6 and 12 m/s.
- **The response to wind is too weak at the calm end.** The model spreads 0.075 cells/step in calm air; the
  published model is near zero (0.4 m/min), which would imply a 340 s step. Over the whole range 0 → 12 m/s
  the simulated rate grows about 11 times; the published one grows about 360 times. In other words the model
  over-spreads calm fires and under-responds to wind under this comparison. This measurement does not
  isolate which model rule causes the disagreement. The 0.95 per-neighbour ignition-probability cap is
  inactive here: the largest flat-grass probability at 12 m/s is about 0.313.
- **There is a separate geometric limit:** a Moore neighbourhood cannot advance farther than one eastward
  column per step. At a fixed step duration this eventually limits the physical speed, while the published
  relation continues growing. Shortening the step raises that physical limit; these runs do not establish
  that the measured 0.825 cells/step at 12 m/s is caused by geometric saturation.

## Shrub and forest: not compared

I could **not** obtain verified published rates for shrub or forest fuels. The pages that would give them
could not be read (publisher and repository pages returned errors or unreadable files). Unverified
search-summary rates are not quoted or used in a comparison. The missing sources and their experimental
conditions remain future work. Simulated values for reference (cells per step, then m/step):
shrub 0.38 → 0.68 cells/step (11 → 20 m)
and forest 0.30 → 0.50 cells/step (9 → 15 m) from calm to 12 m/s. Both respond to wind far less than
grass, and shrub is faster than grass in calm air. Cropland (`cropland_low`) did not sustain a front at
any wind speed, as its low base probability and two-step burn suggest.

## Honest reading

- With a step of about 12 s (the value since model 0.3-provisional; it was 60 s before) the model's grass
  spread is of the right order for
  moderate to strong wind. That is one fuel, one published model, assumed weather, and a front measure of my
  own; it is not calibration evidence.
- Two features disagree with the published grass model regardless of the step length: fast spread in calm
  air and a weak growth with wind. If the maintainer wants the model to follow wind more closely, the change
  would be to `wind_coefficient` and probably `time_step_s` (or a calibrated step), and **needs an ADR and a
  new model version**; it is not made here. Raising the wind coefficient would also move the Kresna
  comparison, so any such change must be reported as a change, never used to raise a score.
- For the report: "a rough check of the grass fuel against the Cheney et al. (1998) model shows a plausible
  speed at moderate wind for a step of about 12 s, a poor match in calm air, and no check yet for shrub and
  forest".

## Reproduce

```
cmake -S sim -B sim/build -DCMAKE_BUILD_TYPE=Release && cmake --build sim/build --config Release
python scripts/data/plausibility.py --engine sim/build/Release/wildfire-sim.exe \
    --config config/spread_model-0.3.yaml --out docs/model/plausibility-results.json
```

32 engine runs (4 fuels × 4 wind speeds × 2 step counts). The original run took about three minutes
on the maintainer's laptop. It writes only the output file.
