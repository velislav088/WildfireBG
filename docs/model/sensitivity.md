# Sensitivity of the spread model

> **Model 0.3-provisional.** This page records model 0.3-provisional, now kept in
> `config/spread_model-0.3.yaml`; rerun it with that file. The live model is 0.4-calibrated
> (`config/spread_model.yaml`, [`calibration.md`](calibration.md)).

Task T-029 (Linear WIL-59). How much the burned area changes when one parameter in
`config/spread_model.yaml` changes and the others stay fixed. **No parameter value was changed:** each
variant ran from a temporary copy of the config.

**Result in one sentence:** the burned area is most sensitive to `fuel_moisture_fraction`, which is the
same as scaling every fuel class's base ignition probability together. A 1 % change in it changes the
mean burned area by about 4.4 %. Next comes `burn_steps` (about 3.6 %). The wind coefficient matters far
less (about 0.3 %), and the slope coefficient has no measurable effect on the *size* of the area here.

Data: [`sensitivity.csv`](sensitivity.csv). Figure: [`sensitivity.svg`](sensitivity.svg). Script:
[`sim/bench/sensitivity.py`](../../sim/bench/sensitivity.py).

![Mean burned area as one parameter is scaled](sensitivity.svg)

## Method

- **Landscape:** `synthetic-01` (512 × 512 cells of 30 m, seed 7), regenerated with
  `scripts/data/make_synthetic_landscape.py`. Its checksums matched the committed manifest. Fuel shares:
  non-burnable 1.8 %, grass 21.7 %, shrub 36.8 %, forest 29.2 %, low cropland 10.5 %.
- **Runs:** CPU reference engine 0.2.0 (commit 97cf080; no engine source has changed between it and
  `main`). 200 members, 400 steps, seed 42, wind 6 m/s toward 225° (the web app's default).
- **Ignition cells:** five, drawn once with a fixed seed (2026) from the burnable cells of the central
  256 × 256 window: (291, 336) shrub, (221, 271) low cropland, (173, 334) forest, (346, 143) shrub,
  (134, 323) shrub.
- **Sweep:** each parameter multiplied by 0.5, 0.6, … 1.5 of its config value. `burn_steps` is scaled
  for every burnable class and rounded to whole steps, at least 1. The `base_ignition` of each class was
  also swept on its own (in the CSV, not in the figure).
- **Measure:** mean burned area per member = sum over cells of `burn_probability` × cell area (km²),
  averaged over the five ignitions.
- **Sensitivity (elasticity):** (area at 1.1× − area at 0.9×) / area at 1.0× / 0.2. It is the percentage
  change in area per 1 % change in the parameter, at the current value.

Reproduce (about 2.5 minutes with 8 jobs on the maintainer's laptop):

```
python scripts/data/make_synthetic_landscape.py --seed 7 --size 512 --out data/synthetic/synthetic-01
python sim/bench/sensitivity.py --config config/spread_model-0.3.yaml --engine <path to wildfire-sim> --jobs 8
```

## Results

Mean burned area per member (km²), mean of the five ignitions. Copied from the script's output for the
CSV in this directory.

| Parameter | Value in config | Elasticity at the current value | Area at 0.5× | Area at 1.0× | Area at 1.5× |
|-----------|-----------------|---------------------------------|--------------|--------------|--------------|
| `fuel_moisture_fraction` (all base probabilities) | 0.30 | **4.40** | 0.02 | 34.83 | 93.26 |
| `burn_steps` (all burnable classes) | 3, 5, 8, 2 | **3.62** | 0.01 | 34.83 | 59.94 |
| `base_ignition` of shrub only | 0.30 | 1.97 | 2.79 | 34.83 | 56.18 |
| `base_ignition` of grass only | 0.45 | 1.92 | 20.90 | 34.83 | 60.96 |
| `base_ignition` of forest only | 0.20 | 0.67 | 19.12 | 34.83 | 44.39 |
| `wind_coefficient` | 0.07 | 0.32 | 30.28 | 34.83 | 40.33 |
| `slope_coefficient` | 1.5 | 0.01 | 34.53 | 34.83 | 34.72 |
| `base_ignition` of low cropland only | 0.15 | 0.00 | 34.79 | 34.83 | 34.87 |

## How to read it

- **The threshold is real and steep.** At 0.7× `fuel_moisture_fraction` (0.21) the mean area is 1.9 km²;
  at 1.0× (0.30) it is 34.8 km²; at 1.5× (0.45) it is 93.3 km². This matches the threshold described in
  the [model specification](spread-model.md#known-limitations). The current value sits on the steep part
  of the curve, so small changes to it change the results a lot.
- **`burn_steps` acts like a threshold too.** Because the countdown runs before spread, a cell spreads in
  `burn_steps` − 1 steps ([step rule](spread-model.md#step-rule)). At 0.5× the values are grass 2,
  shrub 2, forest 4 and low cropland 1. Grass and shrub then spread in a single step, low cropland not
  at all, and fires stop almost at once. Rounding to whole steps (half to even) makes the curve
  uneven: at 0.9× and 1.1× only shrub and forest change, and grass and low cropland stay at 3 and 2.
  The `burn_steps` elasticity is therefore less exact than the others. The values used at each factor
  are in the CSV.
- **Wind and slope mostly change the *shape*, not the *size*.** This measure counts area only. Wind moves
  the burned area downwind and slope moves it uphill (tests `Ensemble.WindPushesFireDownwind` and
  `Ensemble.SlopePushesFireUphill`), but uphill gains and downhill losses roughly cancel in the total.
  A low elasticity here does not mean the parameter does not matter for *where* the fire goes. The
  slope values vary by about ±0.4 km² (about 1 %) without a trend, which is the noise level of a
  200-member ensemble.
- **A fire started in low cropland does not spread.** Ignition 2 (low cropland) burned only its own cell
  (0.001 km²) at every setting. Low cropland has `burn_steps` 2, so it gets one step to spread, at
  p = 0.15 × 0.30 = 0.045 per neighbour before wind and slope. The ignition's area is included in the
  mean, so the mean is lower than for the other four ignitions alone. The relative changes are not
  affected.

## Limits of this analysis

- One synthetic landscape, five ignition points, one wind. Real terrain (Kresna) and other winds may
  give other numbers. The ranking of the strongest parameters is unlikely to change, because they scale
  every ignition probability.
- One parameter at a time. Interactions (for example strong wind *and* a high base probability) are
  not measured.
- This is sensitivity of the *model*, not of real fires. It says which parameters a calibration would
  have to pin down first. It does not say which values are right.
