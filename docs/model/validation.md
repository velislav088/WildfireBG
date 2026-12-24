# Kresna Gorge 2017: comparison with the observed burned area (T-011b)

> **Model 0.3-provisional.** This page records model 0.3-provisional, now kept in
> `config/spread_model-0.3.yaml`; rerun it with that file. The live model is 0.4-calibrated
> (`config/spread_model.yaml`, [`calibration.md`](calibration.md)).

Linear WIL-45. This page has two parts. **Part 1, the plan,** was committed before any comparison
run, so the settings cannot be tuned to the result. **Part 2, the results,** is added afterwards.

**Back-test v2** repeats the test with satellite detections, recorded wind and model 0.4. Its protocol is
frozen in [`backtest-v2-plan.md`](backtest-v2-plan.md) before any run; its results will be added here.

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
