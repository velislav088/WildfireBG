# Kresna Gorge 2017: comparison with the observed burned area (T-011b)

> **Parts 1 to 3 are about older models.** They record model 0.3-provisional and earlier, now kept in
> `config/spread_model-0.3.yaml`; rerun them with that file. **Part 4 tests the live model, 0.4-calibrated**
> (`config/spread_model.yaml`, [`calibration.md`](calibration.md)). **It failed.**

Linear WIL-45 (Parts 1 to 3) and WIL-174 (Part 4). **Part 1, the plan,** was committed before any comparison
run, so the settings cannot be tuned to the result. **Part 2, the results,** is added afterwards.

**Back-test v2** repeats the test with satellite detections, recorded wind and model 0.4. Its protocol is
frozen in [`backtest-v2-plan.md`](backtest-v2-plan.md) before any run. **The model failed it:** see
[Part 4](#part-4-back-test-v2-24-december-2026).

## Part 1: plan (committed before the runs)

### Question

Does the thresholded burn probability of the model, run from the ignition of the August 2017 Kresna
fire, overlap the burned area that Sentinel-2 shows? This is an overlap check, not a calibration.

### Observed burned area

The raster built in T-011a (`data/landscapes/kresna/observed_burned_2017.tif`, 24,164 cells, 2,174.8 ha
on the 30 m grid; method, licence and known error in `docs/data/sources.md`, row D5). Its main
uncertainty is the dNBR threshold: 0.15 gives 1,955.9 ha and 0.2 gives 1,779.3 ha.

### Model run

- Engine: CPU reference, `wildfire-sim run --device cpu`, model version of `config/spread_model.yaml`
  at the commit of the results. Landscape: `data/landscapes/kresna` (checksums pinned in its manifest).
- Ensemble: 500 members, seed 42. Nothing else is varied between runs except what is listed below.
- **Ignition:** cell row 247, column 262 (41.80225 N, 23.15231 E, fuel class 3), the Kresna point already
  used by the demo (`docs/demo.md`, scenario 3), recorded there on 9 November 2026, before this
  comparison. **Assumption:** reports place the start near the village of Mechkul on 24 August 2017
  (BNT, BNR) but give no coordinates; this point is not a surveyed ignition point.
- **Wind:** 6 m/s toward 225° as the primary scenario, again the demo value. **Assumption:** no source
  reports a wind speed or a steady direction; reports only say that the wind turned and was strong,
  and that on 26 August it turned the fire towards firefighters (BTA, Sofia Globe). Because the
  direction is unknown, the sensitivity runs below cover all eight compass directions.
- **Duration:** 400 steps as the primary scenario (the app default). A step has no calibrated
  duration (`docs/model/spread-model.md`); the approximate scale of 12 s (ADR-0023) would make 400 steps
  80 minutes, about a hundred times shorter than the five to six days the real fire lasted, so no step
  count can be matched to it. 100 and 1000 steps are run as sensitivity.

### Runs (fixed now)

| Group | Wind speed | Direction toward | Steps |
|-------|-----------|------------------|-------|
| **Primary** | 6 m/s | 225° | 400 |
| Duration | 6 m/s | 225° | 100, 1000 |
| Direction | 6 m/s | 0°, 45°, 90°, 135°, 180°, 270°, 315° | 400 |
| No wind | 0 m/s | 0° | 400 |

All with the ignition and ensemble above. Eleven runs in all (corrected in Part 2).

### Score

Jaccard index `J = |P ∩ O| / |P ∪ O|`, where `O` is the observed raster and `P` the set of cells with
burn probability at or above a threshold. Thresholds: **0.3, 0.5 and 0.7**, for every run. Also
reported: predicted area in hectares at each threshold, the observed area, and the expected burned
area (sum of probability times 0.09 ha). The primary result is the primary run at threshold 0.5.
The script is `scripts/data/compare_burned_area.py`.

### Rules

- Nothing above is changed after seeing a result. If something is wrong, it is corrected in a
  separate, dated entry below, with the reason, and both results are kept.
- Every run is reported, including the worst. A poor score is reported as it is.
- Parameters in `config/spread_model.yaml` are not changed to improve a score.

### What the number will and will not show

It shows how far the predicted high-probability area and the observed scar overlap for one fire, one
ignition guess and one wind guess. It does not validate the model: one fire cannot, the wind is
unknown, the land-cover to fuel mapping is an assumption, and the observed area itself has an
uncertainty of about 20 percent from the threshold choice alone.

## Part 2: results (10 November 2026)

Added after the runs, in a separate commit from the plan. Engine 0.2.0 (commit `71d99d4`), model
`0.2-provisional`, `--device cpu`, plan commit `e92ff0d`. Reproduce with the commands under
"How to reproduce".

**Correction to the plan, made before looking at any score:** the plan said "twelve runs in all". The
table lists eleven (1 primary, 2 duration, 7 direction, 1 no wind). All eleven were run; none was dropped.

### Result in one sentence

**The model does not reproduce the 2017 scar from this ignition guess.** The primary run, at
threshold 0.5, has a Jaccard index of **0.000** (0.003 at 0.3). The best of the eleven runs reaches
**0.110** at 0.5 (wind toward 90°). This is reported as it is; no setting was changed afterwards.

### Jaccard index and areas (observed burned area 2,174.8 ha)

| Run | Steps | Wind (toward) | Expected burned, ha | J at 0.3 | J at 0.5 | J at 0.7 | Area p ≥ 0.3, ha | Area p ≥ 0.5, ha | Area p ≥ 0.7, ha |
|-----|-------|---------------|---------------------|----------|----------|----------|------------------|------------------|------------------|
| **Primary** | 400 | 6 m/s, 225° | 2,941.6 | 0.003 | **0.000** | 0.000 | 3,606.4 | 3,058.5 | 2,586.8 |
| Duration | 100 | 6 m/s, 225° | 169.1 | 0.000 | 0.000 | 0.000 | 205.0 | 169.4 | 136.9 |
| Duration | 1000 | 6 m/s, 225° | 12,278.9 | 0.037 | 0.029 | 0.017 | 14,142.6 | 13,296.4 | 12,363.0 |
| Direction | 400 | 6 m/s, 0° | 2,751.7 | 0.068 | 0.059 | 0.051 | 3,333.9 | 2,915.2 | 2,436.7 |
| Direction | 400 | 6 m/s, 45° | 2,742.1 | 0.093 | 0.092 | 0.086 | 3,384.4 | 2,944.5 | 2,486.5 |
| Direction | 400 | 6 m/s, 90° | 2,618.0 | 0.124 | 0.110 | 0.096 | 3,325.0 | 2,867.7 | 2,329.9 |
| Direction | 400 | 6 m/s, 135° | 2,728.9 | 0.121 | 0.108 | 0.086 | 3,440.1 | 3,004.7 | 2,495.3 |
| Direction | 400 | 6 m/s, 180° | 3,013.9 | 0.055 | 0.027 | 0.012 | 3,720.7 | 3,227.7 | 2,761.7 |
| Direction | 400 | 6 m/s, 270° | 2,738.9 | 0.000 | 0.000 | 0.000 | 3,088.3 | 2,764.9 | 2,482.7 |
| Direction | 400 | 6 m/s, 315° | 2,642.1 | 0.027 | 0.015 | 0.000 | 3,092.3 | 2,750.9 | 2,322.4 |
| No wind | 400 | 0 m/s | 2,512.8 | 0.063 | 0.057 | 0.041 | 3,182.4 | 2,742.0 | 2,242.0 |

Seed 42, 500 members, ignition cell row 247, column 262 for every run. The numbers are committed in
[`validation-results.jsonl`](validation-results.jsonl), one object per run, as written by
`compare_burned_area.py`. The script refuses two rasters that are not on the same grid (same shape, CRS
and transform); the eleven scores were recomputed with that check and did not change.

![Figure: the primary run and the best of the eleven runs against the observed burned area](figures/kresna-comparison.png)

*Figure. Left: the primary run. Right: the best of the eleven runs (wind toward 90°). Blue is the area
where the burn probability is at least 0.5, red the observed 2017 burned area, the star the assumed
ignition cell, on a hillshade of the tile. Drawn by `scripts/data/plot_comparison.py`.*

### Where the misses come from (post-hoc diagnostic, not a tuned result)

Looked at after the scores, only to explain them, and not used to change any run:

- **The assumed ignition cell is not inside the observed scar.** The nearest observed burned cell is
  about 33 cells (1.0 km) away.
- **The scar lies mostly east and south-east of that cell** (columns 275 to 499, centroid column 391),
  while the high-probability area of the primary run lies to its west (centroid column 197). Wind
  toward the east (90° and 135°) gives the best of the eleven scores, which fits the same picture.
- **The size is of the right order, the place is not.** The predicted area at p ≥ 0.5 is 2,700 to
  3,200 ha for the 400-step runs, against 2,175 ha observed. The 100-step run is far too small (169 ha),
  and the 1000-step run far too large (13,296 ha). This is a consequence of a step having no calibrated
  duration (the scale of 12 s has not been checked for forest and is far too short for the Kresna demo), not evidence that 400 steps is "right": no step count was chosen to match the area.
- Only about 10 percent of the observed scar lies in the area where the primary run has any
  appreciable probability (p ≥ 0.05).

### What this does and does not show

- **It shows** that with an uncertain ignition point and an unknown wind, the model's
  high-probability area can miss the real scar almost completely. The experiment did not separate the two
  inputs the model does not control (ignition point and wind) from possible errors of the model itself, so
  the ignition guess is a plausible explanation of the miss, not a proven cause.
- **It does not show** that the spread model is wrong, or right. The ignition point is a guess near
  Mechkul, the wind is unknown and changed during the fire, one fire is one sample, and the observed
  scar has an uncertainty of about 20 percent from the dNBR threshold alone.
- **It does not justify** changing `config/spread_model.yaml`. No parameter was changed.
- For the report: "unvalidated; a first comparison with the 2017 Kresna fire overlaps poorly
  (Jaccard 0.00 to 0.11), a plausible reason being that the ignition point and the wind are not known (the experiment cannot separate that from model error)".

### Future work

A fair test needs a surveyed ignition point and a wind record for 24 to 29 August 2017 (weather
station data, which was not obtained). Re-running the same eleven runs with those inputs would be a
new, dated entry here, with both results kept.

### How to reproduce

```
python scripts/data/make_bulgaria_landscape.py --tile kresna --out data/landscapes/kresna
python scripts/data/make_kresna_perimeter.py --out data/raw/kresna_2017_dnbr.geojson
python scripts/data/rasterize_perimeter.py --perimeter data/raw/kresna_2017_dnbr.geojson \
    --landscape data/landscapes/kresna --out data/landscapes/kresna/observed_burned_2017.tif
# for each row of the plan: write request.json (ignition row 247, col 262; ensemble 500, seed 42)
wildfire-sim run --config config/spread_model-0.3.yaml --request request.json \
    --landscape data/landscapes/kresna --out <empty dir> --device cpu
python scripts/data/compare_burned_area.py --observed data/landscapes/kresna/observed_burned_2017.tif \
    --run primary=<dir> --run steps100=<dir> ...
```

## Sources for the ignition and the wind

- Origin near the village of Mechkul, started 24 August 2017, controlled 29 August: BNT and BNR
  reports (bntnews.bg, bnr.bg).
- Wind turning the fire towards firefighters on 26 August: BTA and Sofia Globe reports.
- Burned area 2,199.1 ha, 96 percent from the August fire: Gikov and Dimitrov (2019), Journal of the
  Bulgarian Geographical Society 40: 10–16, doi 10.3897/jbgs.2019.40.2.

## Part 3: fitted reconstruction (17 November 2026)

**This is fitting after seeing the data. It is not validation.** Parts 1 and 2 above are unchanged.
The question here is a different one: how well can the model reproduce the 2017 scar when the
ignition cell, the wind and the length are searched for, with the observed scar known? The answer
gives one example of what the model can do when helped, found by a finite random search. It does
not establish the best score that is possible. It says nothing about how it predicts a fire it has not
seen, and a good score here must not be quoted as accuracy.

### Method (`scripts/data/fit_kresna.py`)

- **Search space:** the ignition cell, uniform over the 86,629 burnable cells in or within 1.5 km
  (square) of the observed scar; wind direction uniform over 0 to 360°; wind speed uniform over 0 to
  12 m/s; steps uniform over 100 to 1000.
- **Stage 1, screening:** 1,500 random settings, 50 members each. **Stage 2:** the 12 best by
  Jaccard index at the 0.5 threshold, run again with 500 members and a different seed, so that the
  reported value is not the maximum of noisy screening scores.
- **Score:** as in Part 1 (Jaccard index of the cells at or above a threshold against the observed
  raster; 0.5 is the headline). The model, `config/spread_model.yaml` (`0.3-provisional`) and the
  engine are not changed. Seed 2017.
- **Record:** every run, also the worst, is in `runs.jsonl` of the output directory; the summary is
  committed as [`kresna-fit-results.json`](kresna-fit-results.json).
- **Devices:** the search was run twice with the same seed: on the **GPU** (NVIDIA GeForce RTX 5050
  Laptop, CUDA engine, one process) and on the **CPU** reference engine (4 processes). The GPU run is
  the one recorded in [`kresna-fit-results.json`](kresna-fit-results.json); the CPU run is kept in
  [`kresna-fit-results-cpu.json`](kresna-fit-results-cpu.json).

### Result

- 1,512 engine runs (1,500 screening and 12 final). **GPU: 241 s of engine time in all** (368 s wall
  time, including starting the engine 1,512 times). On the CPU the same runs took 2,172 s of engine time
  (590 s wall time with 4 processes), about nine times more engine time.
- **The CPU and GPU runs agree:** the same settings, and the same Jaccard index and predicted
  area (to the rounding of 0.0001 and 0.1 ha) in all 1,512 runs.
- **Best Jaccard index: 0.23 at the 0.5 threshold** (0.24 at 0.3, 0.21 at 0.7), for an ignition at row
  411, column 374 (outside the scar), wind 11.7 m/s toward 33° and 478 steps. Its predicted area is
  4,054 ha against 2,175 ha observed, so it overlaps a part of the scar by covering about twice its area.
- **Spread of the best:** the 12 final runs lie between 0.19 and 0.23 (median 0.21). Their settings
  differ a lot (wind speeds of 4 to 12 m/s, directions in every sector, 228 to 578 steps), so the score
  does not point to one "right" setting. In the screening, the median score is 0.04, the 90th percentile
  0.13, and 268 of 1,500 settings score exactly 0.
- For comparison, the guessed settings of Part 2 scored 0.00 (primary) and 0.11 (best of eleven).
- The screening scores of the 12 finalists (0.19 to 0.24) are a little higher than their final scores:
  choosing the best of many noisy runs flatters it, which is why the final stage exists.

### How to read it

- With every free setting searched for the answer, the best overlap found in this search is 0.23. A
  random search of 1,500 settings cannot show that no setting does better. The model
  reproduces the size order of the fire but not its shape: the scar is two separate parts, the real fire
  lasted six days with changing wind, and the model has a constant wind, no suppression and no
  spotting. These limits are listed in `spread-model.md`.
- Nothing was tuned in the model to improve the score, and none of these settings is a finding about the
  real fire: a wind of 12 m/s toward 33° is not reported by any source.
- Wording for the report and the deck: "With the ignition and wind searched for after seeing the burned
  area, the best overlap is 0.23. This is a fit, not a validation."

### Reproduce

```
python scripts/data/fit_kresna.py --engine <wildfire-sim> --out data/runs/fit-kresna \
    --seed 2017 --device cuda --screen-runs 1500 --workers 1   # or --device cpu --workers 4
python scripts/data/export_kresna_scar.py --perimeter data/raw/kresna_2017_dnbr.geojson \
    --out docs/data/kresna-2017-observed-scar.geojson
```

The observed scar is exported (22 kB, simplified to 30 m) to
[`docs/data/kresna-2017-observed-scar.geojson`](../data/kresna-2017-observed-scar.geojson) with its
attribution, for the web app (T-073).

## Part 4: back-test v2 (24 December 2026)

The protocol, [`backtest-v2-plan.md`](backtest-v2-plan.md), was merged to `main` in
`adb8a389bd69e029ddb29fcfe85a6d56c4f36fe2` before any run and has not changed since. The first engine
call started at 03:56 UTC, seven minutes after that merge. Model `0.4-calibrated`, engine 0.3.0.

The engine flags every run `outside_calibrated_domain`. The model was calibrated for wind of 2 to 12 m/s. In the
ERA5 series 44 of the 49 hourly values are below 2 m/s, and the run without wind has a fixed 0 m/s.

### Result in one sentence

**Model 0.4 failed the test, on timing and on shape.** Over 48 hours its predicted area (p ≥ 0.5) reached
16 of the 96 later satellite detections: a hit rate of **0.167**, where the pass mark is 0.50. Its overlap
with the final scar is a Jaccard index of **0.056**, where the pass mark is 0.30. The assumption that the fire
never left its first detections scores better on both: 26 detections and 0.070.

Both scores are also below the absolute fail limits of the plan (0.25 and 0.15), so the verdict does not
depend on the two references. That matters because the scores of "no spread" had been computed, unseen,
before the merge (see the plan). Seeds 43 and 44 give the same grades.

### Beside v1

| | v1, primary | v1, best of eleven | Fit after seeing the scar (Part 3, not a test) | **v2, primary** |
|---|---|---|---|---|
| Date | 10 November | 10 November | 17 November | 24 December |
| Model | 0.2-provisional | 0.2-provisional | 0.3-provisional | **0.4-calibrated** |
| Ignition | guess near Mechkul | same guess | searched for | first VIIRS detections |
| Wind | guess, 6 m/s toward 225° | 6 m/s toward 90° | searched for, 11.7 m/s toward 33° | ERA5, hourly, 0.2 to 2.1 m/s |
| Fuel map | 2019, after the fire | 2019, after the fire | 2019, after the fire | 2016, made partly from images after the fire |
| Length | 400 steps, no calibrated duration | 400 steps, no calibrated duration | 478 steps, no calibrated duration | 48 hours, 28,800 steps |
| Members, seed | 500, 42 | 500, 42 | 500, 62580374 | 500, 42 |
| Area at p ≥ 0.5, ha (observed 2,174.8) | 3,058.5 | 2,867.7 | 4,054 | **252.6** |
| Jaccard index at p ≥ 0.5 | 0.000 | 0.110 | 0.23 | **0.056** |
| Hit rate on later detections | not measured | not measured | not measured | **0.167** (16 of 96) |

The step from 0.000 to 0.056 does not measure a better model: the ignition, wind, fuels and length
changed too.

### All runs

500 members each. Fifteen runs, all reported, and one row computed from the ten ignition runs. The primary
run decides the verdict; the two other seeds could only have made it inconclusive. "No spread" is the same
for every row: **26 of 96 detections (0.271), Jaccard 0.070, 182.2 ha.** Except for fuels-2019, all rows use
the 2016 fuels, made partly from images after the fire.

| Run | Seed | Hits of 96 | Hit rate | Circle: hits | J at 0.3 | J at 0.5 | J at 0.7 | Circle: J at 0.5 | Area p ≥ 0.5, ha | Timing | Shape |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **primary** | 42 | 16 | **0.167** | 15 | 0.064 | **0.056** | 0.049 | 0.090 | 252.6 | fail | fail |
| seed-43 | 43 | 16 | 0.167 | 15 | 0.065 | 0.057 | 0.049 | 0.091 | 257.8 | fail | fail |
| seed-44 | 44 | 16 | 0.167 | 15 | 0.064 | 0.057 | 0.049 | 0.090 | 252.2 | fail | fail |
| ignition-01 | 101 | 7 | 0.073 | 9 | 0.006 | 0.004 | 0.004 | 0.004 | 9.6 | fail | fail |
| ignition-02 | 102 | 10 | 0.104 | 12 | 0.065 | 0.052 | 0.042 | 0.066 | 162.2 | fail | fail |
| ignition-03 | 103 | 7 | 0.073 | 7 | 0.075 | 0.065 | 0.049 | 0.083 | 185.8 | fail | fail |
| ignition-04 | 104 | 10 | 0.104 | 8 | 0.060 | 0.052 | 0.037 | 0.063 | 163.4 | fail | fail |
| ignition-05 | 105 | 9 | 0.094 | 9 | 0.056 | 0.046 | 0.005 | 0.058 | 142.0 | fail | fail |
| ignition-06 | 106 | 16 | 0.167 | 13 | 0.063 | 0.056 | 0.049 | 0.082 | 256.6 | fail | fail |
| ignition-07 | 107 | 10 | 0.104 | 12 | 0.075 | 0.069 | 0.060 | 0.083 | 309.2 | fail | fail |
| ignition-08 | 108 | 13 | 0.135 | 11 | 0.061 | 0.055 | 0.052 | 0.056 | 261.7 | fail | fail |
| ignition-09 | 109 | 12 | 0.125 | 11 | 0.058 | 0.052 | 0.047 | 0.051 | 263.6 | fail | fail |
| ignition-10 | 110 | 13 | 0.135 | 10 | 0.060 | 0.054 | 0.051 | 0.047 | 268.4 | fail | fail |
| fuels-2019 (**fuels after the fire**) | 42 | 33 | 0.344 | 27 | 0.493 | 0.496 | 0.005 | 0.211 | 1,214.2 | inconclusive | pass |
| calm | 42 | 15 | 0.156 | 16 | 0.056 | 0.050 | 0.043 | 0.096 | 276.9 | fail | fail |
| all-ten-starts | 101–110 | 25 | 0.260 | 28 | 0.108 | 0.103 | 0.098 | 0.143 | 537.3 | – | – |

![Figure: the primary run and the run with the 2019 fuels against the observed burned area](figures/kresna-comparison-v2.png)

*Figure. Left: the primary run, which decides the verdict, with the 2016 fuels, made partly from images after
the fire. Right: the same run with the 2019 fuels, made after the fire. Blue is the area where the burn
probability is at least 0.5, red the observed 2017 burned area, the star the ignition cell. Drawn by
`scripts/data/plot_comparison.py`.*

### Sensitivity to the 2019 fuel map

The run with the 2019 fuels has the grade "inconclusive" for timing (33 of 96) and "pass" for shape
(Jaccard index 0.496). Both grades are what the plan's rules give for this run. They show how much the result
depends on the fuel map, and they must not be quoted as accuracy, because that map was made after the fire:

| Share of the cells | Inside the scar, 2016 map | Inside the scar, 2019 map | Outside, 2016 map | Outside, 2019 map |
|---|---|---|---|---|
| Forest | 78.2 % | 30.0 % | 80.2 % | 80.0 % |
| Grass | 8.7 % | 33.5 % | 6.0 % | 6.2 % |
| Cropland or low vegetation | 1.5 % | 27.7 % | 3.1 % | 3.2 % |

Between the two maps the fuel class changed in 52.1 % of the cells inside the scar and in 0.26 % outside. Most
of that is forest that became grass or low vegetation, where the model spreads faster. Of this run's area
at p ≥ 0.5, 64 % was forest in 2016 and is not forest in 2019. The scar itself was not an input, but the map
very likely carries traces of the fire's outcome. At p ≥ 0.7 the overlap of this run is 0.005. The plan had
labelled it "fuels after the fire" in advance and gave it no part in the verdict.

**This also touches v1.** The runs of Parts 2 and 3 used the same 2019 fuel map, and those parts do not say
so. Their numbers stay as they are.

### Hits at each overpass, primary run

| UTC | Minutes after time zero | Satellite | Detections | Model | No spread | Circle |
|---|---|---|---|---|---|---|
| 24 Aug 11:44 | 53 | Aqua | 6 | 2 | 5 | 2 |
| 24 Aug 12:31 | 100 | S-NPP | 17 | 6 | 11 | 4 |
| 24 Aug 19:32 | 521 | Terra | 1 | 0 | 0 | 0 |
| 24 Aug 21:10 | 619 | Terra | 2 | 2 | 2 | 2 |
| 25 Aug 00:49 | 838 | S-NPP | 35 | 4 | 5 | 4 |
| 25 Aug 09:09 | 1,338 | Terra | 2 | 0 | 0 | 0 |
| 25 Aug 10:32 | 1,421 | S-NPP | 8 | 0 | 0 | 0 |
| 25 Aug 10:49 | 1,438 | Aqua | 1 | 0 | 0 | 0 |
| 25 Aug 12:12 | 1,521 | S-NPP | 5 | 0 | 0 | 0 |
| 25 Aug 20:15 | 2,004 | Terra | 1 | 0 | 0 | 1 |
| 26 Aug 00:26 | 2,255 | Aqua | 1 | 1 | 1 | 1 |
| 26 Aug 00:30 | 2,259 | S-NPP | 17 | 1 | 2 | 1 |

In the first three hours the model covers 8 of 23 detections, "no spread" 16 and the circle 6.
At 48 hours, 56.1 ha of the model's 252.6 ha lie outside every footprint of this fire.

### Checks

- **CPU against GPU:** the primary run is the same in every cell of the 13 rasters. The largest difference is
  0 of 500 members; the plan allows 5.
- **Repeat:** all 15 runs, the CPU check and the scoring were done again from a fresh clone, with a second
  build of the engine. Every count is identical, and so is every raster, byte for byte.
- **Void sets:** none. No engine call failed.
- **Second calculation:** the hits of the model and of "no spread", and the Jaccard index of the primary,
  fuels-2019, calm and "no spread" areas, were computed again without the scorer
  (`scripts/data/backtest_v2_diagnostics.py`). They agree.

### Where the misses come from (post-hoc, not used to change any run)

Looked at after the scores, only to explain them. The numbers are from
`scripts/data/backtest_v2_diagnostics.py`.

- **At the overpasses, the predicted area stayed too close to the start.** At 00:49 UTC, 14 hours after
  time zero, the satellite saw 35 detections. The nearest cells of their footprints are 2.2 km from the model's
  ignition cell in the median, and 6.0 km at most. The area with p ≥ 0.5 reached 0.95 km from that cell and
  touched 4 of the 35 footprints. This does not measure the speed of the real fire: its true start is not
  known, and VIIRS had already recorded ten detections at time zero.
- **Compared with the final scar, the area is small and in another place.** After 48 hours it reaches 1.8 km
  from the ignition cell, and its centre is 0.45 km north of it. The centre of the final scar is 3.0 km south
  and 1.6 km east of that cell, and the scar extends to 9.1 km. The scar is from the end of a fire of five to
  six days, so the burned area at 48 hours is not known.
- **The wind series changes the two scores little.** Without wind the model reaches 15 detections instead of
  16, and the Jaccard index is 0.050 instead of 0.056. The final areas (p ≥ 0.5) still differ in 588 cells.
- **About 80 % of the 2016 map is forest,** the class in which model 0.4 spreads slowest.
- **Combining ten starts helps, but not enough.** The row all-ten-starts combines ten separate runs. It is not
  one fire with ten burning cells. It scores better than the primary run (25 detections, Jaccard 0.103) and
  misses both pass marks. "No spread" reaches 26 detections, and the circle of this row 28.

These are observations, not proven causes. The test cannot separate the coarse wind, the fuel map and the
missing processes (gusts, slope winds, crown fire, spotting) from errors of the model itself.

### What this does and does not show

- **It shows** that model 0.4, started from the first satellite detections with ERA5 wind and the 2016 fuels,
  missed most of the later detections in the first 48 hours. Its area was about a ninth of the final scar, and
  only half of it lay inside the scar.
- **It does not show** how the model does on other fires, in grass, or in stronger wind. One fire is one
  sample.
- **It does not justify** changing `config/spread_model.yaml`, and nothing was changed.
- **Wording:** times such as "in 3 hours" stay cautious in the app and the documents. For pages and reports:
  "In a test fixed in advance, the model failed on the 2017 Kresna fire. Over 48 hours its predicted area
  reached 16 of 96 later satellite detections, and its overlap with the final burned area was 0.06 on a scale
  from 0 to 1."

### Download

The inputs and all runs, with requests, rasters, manifests and call logs, are in the pre-release
[`backtest-v2-2026-12-24`](https://github.com/velislav088/WildfireBG/releases/tag/backtest-v2-2026-12-24).
`complete.json` in each set has the SHA-256 of every file, and the committed
[`backtest-v2-results.json`](backtest-v2-results.json) has the SHA-256 of each `complete.json`.

| Content | File | SHA-256 |
|---|---|---|
| The pinned inputs | [`backtest-v2-inputs.zip`](https://github.com/velislav088/WildfireBG/releases/download/backtest-v2-2026-12-24/backtest-v2-inputs.zip) | `7b4bbf00f7635e7f1fdfd2d3b079c5a5564a3548b6acde9bf6cfedb032d7d5af` |
| First set, GPU: 15 runs | [`backtest-v2-first-cuda.zip`](https://github.com/velislav088/WildfireBG/releases/download/backtest-v2-2026-12-24/backtest-v2-first-cuda.zip) | `e2ca0584dbaa56fb6049fdec060f2a37d67dbf8f95f5f45751b6229566d2e895` |
| First set, CPU: the primary run | [`backtest-v2-first-cpu.zip`](https://github.com/velislav088/WildfireBG/releases/download/backtest-v2-2026-12-24/backtest-v2-first-cpu.zip) | `7f794f31bce63edab30c318161daae7b8aaff5aa54afbf80488b3d18f706791d` |
| Repeat, GPU: 15 runs | [`backtest-v2-repeat-cuda.zip`](https://github.com/velislav088/WildfireBG/releases/download/backtest-v2-2026-12-24/backtest-v2-repeat-cuda.zip) | `c2e337c926b0a25bb8158275c0ec284fe2dc754c66ea4101f311cb1181d6e6d6` |
| Repeat, CPU: the primary run | [`backtest-v2-repeat-cpu.zip`](https://github.com/velislav088/WildfireBG/releases/download/backtest-v2-2026-12-24/backtest-v2-repeat-cpu.zip) | `7f83a1fed1a807a57f54b915d50d089b70048bdf8f48426c260a1509130d350e` |

To repeat it, unpack the inputs in a checkout with the full history and use the commands of the
[plan](backtest-v2-plan.md#commands), with the registration above. For the second calculation:

```
python scripts/data/backtest_v2_diagnostics.py --runs data/runs/backtest-v2/cuda
```
