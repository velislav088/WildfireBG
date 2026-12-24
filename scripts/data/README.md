# scripts/data

Scripts that fetch or generate landscape data. Raw data is never committed; each script
writes checksums to a manifest (see `docs/data/sources.md`).

## make_synthetic_landscape.py (T-004, source S0)

Deterministic synthetic landscape: `elevation.tif` (float32, 0–600 m), `fuel.tif` (uint8, classes
0–4 from `config/spread_model.yaml`), and `manifest.json` (grid, 30 m cells, `sources: ["synthetic"]`,
SHA-256 checksums, generator version and seed). The elevation and fuel rules are in the script's
docstring. Rasters use the ADR-0012 GeoTIFF subset, which the engine reads.

Requires Python 3.12+ and numpy.

```
# 64x64 engine test fixture (committed)
python scripts/data/make_synthetic_landscape.py --seed 7 --size 64 --out sim/tests/fixtures/landscape_small

# 512x512 demo landscape (rasters not committed; the committed manifest.json pins their checksums)
python scripts/data/make_synthetic_landscape.py --seed 7 --size 512 --out data/synthetic/synthetic-01
```

The same seed and size give byte-identical files on the same platform. Elevation is rounded to
0.1 m, so small `sin()` differences between platforms almost never change the bytes. If the engine
reports a checksum mismatch (exit 3) after regeneration on another platform, regenerate, then compare
with the committed manifest before changing anything.

Tests: `python scripts/data/test_make_synthetic_landscape.py`. They also run in CTest as
`synthetic_landscape_generator` when Python with numpy is found, and are skipped otherwise.

## make_bulgaria_landscape.py (T-008, sources D1 and D2)

Builds a real landscape of Bulgaria in the engine format: elevation from the Copernicus DEM GLO-30
and fuel classes from Copernicus Global Land Cover 100 m (2019), on a 512 × 512 grid of 30 m cells
in the tile's UTM zone. One tile so far: `kresna` ("Kresna Gorge", centre 41.80 N 23.15 E,
EPSG:32634), the area of the August 2017 fire.

```
pip install -r scripts/data/requirements.txt
python scripts/data/make_bulgaria_landscape.py --tile kresna --out data/landscapes/kresna
```

- Sources are cached in `data/cache/` (ignored by git) and checked against the SHA-256 pins in
  `data/manifest.json` on every run. A changed source stops the script. A source with no pin is an
  error; after checking a new source by hand, record its pin with
  `--pin --retrieved YYYY-MM-DD`.
- The DEM tile (44 MB) is downloaded whole. The land cover is read as a window over HTTP range
  requests from the 1.7 GB global file on Zenodo, and the pin covers that window.
- Elevation is resampled bilinearly, land cover by nearest neighbour (effective resolution about
  100 m). The land-cover to fuel table is an assumption, documented in `docs/data/sources.md`.
- Re-running gives byte-identical files on the same platform. Only the tile's `manifest.json` is
  committed (`data/landscapes/kresna/manifest.json`); the rasters are rebuilt by the script.
- The script prints the bounds (lon/lat and UTM), the elevation range and the share of each fuel class.

Tests (no network): `python scripts/data/test_make_bulgaria_landscape.py`, also in CTest as
`bulgaria_landscape_pipeline`. Tests that need rasterio skip themselves when it is not installed.

## Observed burned-area perimeter (T-011a)

`rasterize_perimeter.py` rasterises an observed perimeter onto a landscape grid for the Kresna 2017
comparison. The perimeter is a GeoJSON file in WGS 84 kept **outside git**; the output is a uint8
GeoTIFF (1 burned, 0 not) on exactly the grid of the tile's `fuel.tif`. A cell is burned when its
centre is inside the perimeter; holes are respected.

```
python scripts/data/rasterize_perimeter.py --perimeter <outside-git>/kresna_2017.geojson     --landscape data/landscapes/kresna --out data/landscapes/kresna/observed_burned_2017.tif
```

It prints a JSON summary: burned cells and hectares, the SHA-256 of the perimeter file (record it
in `docs/data/sources.md`, row D5) and whether the perimeter extends beyond the tile. A perimeter in
another CRS is rejected; reproject it first.

The Kresna 2017 perimeter itself is rebuilt from Sentinel-2 by `make_kresna_perimeter.py` (method,
licence and known error in `docs/data/sources.md`, row D5). The windows (about 11 MB) are read over
HTTP range requests, cached in `data/cache/kresna_2017/` and checked against SHA-256 pins:

```
python scripts/data/make_kresna_perimeter.py --out data/raw/kresna_2017_dnbr.geojson
python scripts/data/rasterize_perimeter.py --perimeter data/raw/kresna_2017_dnbr.geojson     --landscape data/landscapes/kresna --out data/landscapes/kresna/observed_burned_2017.tif
```

Expected: 2,175.6 ha in 2 components, then 24,164 burned cells (2,174.8 ha) on the tile.
`--threshold` changes the dNBR threshold (default 0.1). Tests (no network):
`python scripts/data/test_make_kresna_perimeter.py`, CTest `kresna_perimeter_dnbr`.

Tests (no network): `python scripts/data/test_rasterize_perimeter.py`, also in CTest as
`perimeter_rasterization`. They skip themselves (exit 77) without numpy and rasterio.

## time_scale.py (T-060, ADR-0023)

What one simulation step could mean in seconds. Reads `docs/model/plausibility-results.json`
(`plausibility.py`, T-040) and prints every number of ADR-0023: the step duration implied by the
published grass model, the median taken as the proposed scale, what it makes of the app's 100, 400 and
1000 steps, and the model's own shrub and forest speeds in km/h. Standard library only; it changes and
writes nothing. `python scripts/data/test_time_scale.py` runs its tests.

## fire_targets.py (ADR-0029, A1)

The published head-fire speeds that the calibration fits the model to, for one dry day (moisture
scenario D1L1) and the 10 m open wind:
- grass: Cheney et al. 1998;
- shrub, forest and cropland: Rothermel as the BehavePlus engine computes it, with Scott and Burgan's
  SH2, TU1 (sheltered) and GR1.

`python scripts/data/fire_targets.py` prints the targets of the sweep. Standard library only.
`python scripts/data/test_fire_targets.py` runs its tests, also in CTest as `fire_targets`.

## calibrate_spread.py (ADR-0029, A1)

Fits `burn_steps` and, together, `base_ignition`, `wind_coefficient` and `slope_coefficient` per fuel
class (ADR-0029, Amendments 1 and 2) to `fire_targets.py`. Then it checks the fit with engine runs on 30 m and 60 m grids, and writes
`config/spread_model.yaml`, `docs/model/calibration.md` and `docs/model/calibration-results.json`.
The method is in `docs/superpowers/plans/2026-12-10-A1-calibration.md` and in the generated page.
Engine runs are cached in `--work`, so a rerun resumes.

    python scripts/data/calibrate_spread.py --engine sim/build-sm75/wildfire-sim --device cuda \
        --work ~/wf-calib-work --landscape data/landscapes/kresna

Exit 0: every class passes. Exit 3: a class failed; no config is written, and the page says which.
`--quick` runs a reduced sweep for testing the script, and its page says so. Needs numpy, PyYAML and
rasterio. `python scripts/data/test_calibrate_spread.py` runs the tests of its pure parts, also in
CTest as `calibration_fit`.

## Fitted reconstruction of Kresna 2017 (T-072)

`fit_kresna.py` searches the ignition cell, wind and steps for the best overlap with the observed scar (fitting, not validation; `docs/model/validation.md`, Part 3). `export_kresna_scar.py` writes the simplified scar GeoJSON for the web app. Both need numpy and rasterio for the fit, and only the standard library for the export.

## Kresna back-test v2 inputs (A2, ADR-0029 items 18 to 20)

The inputs of the second Kresna back-test. The protocol is in `docs/model/backtest-v2-plan.md`;
only `backtest_v2.py run` starts the engine. Downloads go to `data/raw/` and derived files to
`data/cache/` (both ignored by git). Only the manifest
`data/landscapes/kresna/backtest-v2-inputs.json` is committed: source, URL, retrieval date,
licence and SHA-256 of every input, time zero, the ignition detections and footprints, and the wind
series.

The dates below are part of the frozen files: `--retrieved` is written into them, so another date gives
other hashes and `backtest_v2.py` refuses the result, even when the data are the same.

```
# 1. FIRMS archive detections (VIIRS S-NPP and MODIS), 23 August to 1 September 2017.
#    Needs a FIRMS MAP_KEY in FIRMS_MAP_KEY; the key is never printed or saved.
python scripts/data/fetch_firms.py --out data/raw/firms/kresna-2017 --retrieved 2026-12-11
# 2. Overpasses with or without a detection (NASA CMR granule metadata, no key).
python scripts/data/fetch_overpasses.py --out data/cache/backtest-v2/overpasses.json --retrieved 2026-12-11
# 3. The Kresna landscape (2019 fuels), then the same tile from the 2016 epoch.
python scripts/data/make_bulgaria_landscape.py --tile kresna --out data/landscapes/kresna
#    2016 fuels: the same tile from the 2016 land-cover epoch (pinned in data/manifest.json).
python scripts/data/make_bulgaria_landscape.py --tile kresna --land-cover-epoch 2016 \
    --out data/cache/backtest-v2/kresna-prefire-2016
# 4. Time zero, ignition, the ERA5 wind (Open-Meteo, no key) and the manifest. Needs the Kresna
#    landscape (2019 fuels) in data/landscapes/kresna for the fuel comparison.
python scripts/data/backtest_v2_inputs.py --retrieved 2026-12-11
# 5. The observed scar on the grid (scoring data).
python scripts/data/make_kresna_perimeter.py --out data/raw/kresna_2017_dnbr.geojson
python scripts/data/rasterize_perimeter.py --perimeter data/raw/kresna_2017_dnbr.geojson \
    --landscape data/landscapes/kresna --out data/landscapes/kresna/observed_burned_2017.tif
# Optional: the fuel comparison alone.
python scripts/data/compare_fuel_epochs.py --before data/cache/backtest-v2/kresna-prefire-2016 \
    --after data/landscapes/kresna --scar docs/data/kresna-2017-observed-scar.geojson \
    --out data/cache/backtest-v2/fuel-epochs.json
```

- `fetch_firms.py`: the FIRMS area API, sources `VIIRS_SNPP_SP` and `MODIS_SP`, in chunks of five
  days (the API's limit). Keeps every column. Errors are redacted; saved URLs hold `[MAP_KEY]`.
- `fetch_overpasses.py`: granules of VNP14IMG, MOD14 and MYD14 over the box, with their footprint
  polygons. Gives the gap to the previous overpass that covered a place (item 20).
- `fetch_era5_wind.py`: ERA5 (`models=era5`) hourly 10 m wind in m/s and UTC for the ERA5 cell of
  the ignition point, turned into an engine `wind_series` by item 19. It can also be run alone
  (`--lat --lon --t0`).
- `compare_fuel_epochs.py`: fuel class counts of two layers, overall and inside the observed scar.
- `backtest_v2_inputs.py`: footprints (`scan` × `track` km rectangles), the detections of this fire
  (centre inside the Kresna landscape; the scar is not used), time zero, the ignition cell and the
  manifest. Re-running it gives the same manifest byte for byte.

- `backtest_v2.py`: the protocol as code. `build` compiles the engine, `run` starts the pre-registered
  runs, `score` checks them and writes scores and grades, `confirm` compares them with the repeat and
  writes the verdict. All refuse to work unless the protocol files are identical to the commit that
  added the plan to `origin/main`.
- `backtest_v2_diagnostics.py`: the main scores again without the scorer, and the distances and fuel shares
  that explain the misses (`validation.md`, Part 4). It reads a finished set and starts nothing.

Tests (no network, no engine): `test_fetch_firms.py`, `test_fetch_overpasses.py`,
`test_fetch_era5_wind.py`, `test_compare_fuel_epochs.py`, `test_backtest_v2_inputs.py`,
`test_backtest_v2.py`, `test_backtest_v2_diagnostics.py`, also in CTest as `backtest_v2_*`.
