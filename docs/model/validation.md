# Kresna Gorge 2017: comparison with the observed burned area (T-011b)

Linear WIL-45. This page has two parts. **Part 1, the plan,** was committed before any comparison
run, so the settings cannot be tuned to the result. **Part 2, the results,** is added afterwards.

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
  duration (`docs/model/spread-model.md`), so no step count can be matched to the five to six days the
  real fire lasted. 100 and 1000 steps are run as sensitivity.

### Runs (fixed now)

| Group | Wind speed | Direction toward | Steps |
|-------|-----------|------------------|-------|
| **Primary** | 6 m/s | 225° | 400 |
| Duration | 6 m/s | 225° | 100, 1000 |
| Direction | 6 m/s | 0°, 45°, 90°, 135°, 180°, 270°, 315° | 400 |
| No wind | 0 m/s | 0° | 400 |

All with the ignition and ensemble above. Twelve runs in all.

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
