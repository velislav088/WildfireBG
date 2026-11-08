# Checkpoint: 2026-11-09, claude, T-008 Bulgaria landscape pipeline

- **Agent:** claude
- **Session length:** part of one session (after T-005)
- **Sprint:** 1
- **Branch(es):** `feat/T-008-bulgaria-landscape-pipeline`
- **PR(s):** T-008 PR (closes #24)

## Done this session

- Source checks before downloading:
  - D1 Copernicus DEM GLO-30 public instance (COP-DEM-GLO-30-F) on AWS Open Data, no account.
    Licence read in the Copernicus Contributing Missions licence document (2025-06): reproduction,
    distribution and adaptation are free of charge, with the Article 6 notices.
  - D2 Copernicus Global Land Cover 100 m: the old VITO per-tile URLs return 404. Zenodo record
    3939050 (v3.0.1, epoch 2019) has no account and is CC BY 4.0. The maintainer approved CC BY 4.0, and
    approved reading a window over HTTP range requests (the global file is 1.7 GB) with the window pinned.
- `scripts/data/make_bulgaria_landscape.py`: tile `kresna` ("Kresna Gorge", centre 41.80 N 23.15 E,
  EPSG:32634, 512 × 512 × 30 m). The DEM is resampled bilinearly, the land cover by nearest neighbour.
  The fuel mapping table is the brief's, marked as an assumption. A class not in the table stops the
  script. The cache is in `data/cache/`, pins are in `data/manifest.json`, `--pin --retrieved` records
  new pins, and a changed source fails loudly.
- `scripts/data/geotiff_subset.py`: the ADR-0012 writer, extracted from the T-004 generator and
  parameterised by origin and EPSG. Synthetic output is byte-identical (committed-fixture test).
- Tests: `scripts/data/test_make_bulgaria_landscape.py` (12, no network, CTest
  `bulgaria_landscape_pipeline`). With numpy only (as on CI), 11 pass and 1 rasterio test skips.
- Docs: `docs/data/sources.md` (D1 and D2 "In use", the fuel table, resampling),
  `docs/data/ATTRIBUTION.md` (exact DEM notices, CC BY 4.0 citation of the land cover),
  `scripts/data/README.md`, `scripts/data/requirements.txt` (numpy 2.5.4, rasterio 1.5.2).

## Decisions made or changed

- Maintainer, this session: D2 is used under CC BY 4.0 from Zenodo, read as a pinned window.
- No ADR.

## Contracts touched

- `docs/engine-interface.md`: none. The tile manifest adds `tile`, `centre`, `bounds`,
  `fuel_mapping`, `resampling` and `generator`, which the engine ignores (unknown manifest fields).
- `docs/api.md`: none. `config/spread_model.yaml`: none.

## Tests and checks

- Build: `python scripts/data/make_bulgaria_landscape.py --tile kresna --out data/landscapes/kresna`.
  Bounds 23.05518 41.72916 to 23.24456 41.87087 (lon/lat), 670920 4622130 to 686280 4637490
  (EPSG:32634). Elevation 174.5 to 1759.6 m. Fuel: non_burnable 1.16 %, grass 8.69 %, shrub 9.37 %,
  forest 75.37 %, cropland_low 5.41 %.
- A re-run gives byte-identical `elevation.tif`, `fuel.tif` and `manifest.json`. After deleting
  the cached land cover window, a fresh fetch reproduces the pinned bytes. Appending one byte to the
  cached window stops the build with a SHA-256 error (exit 1).
- Engine: `wildfire-sim run` (verification on), ignition 256,256 (forest), wind 6 m/s toward 45°,
  500 members, seed 42: exit 0. 58,089 cells with p > 0, 41.2 km² with p > 0.05. GDAL reads the
  output as GTiff float32, EPSG:32634, origin 670920 4637490. The CUDA engine gives a byte-identical
  `burn_probability.tif` for the same run.
- `ctest --test-dir sim/build`: 61 of 61 passed. SPDX and commit checks passed.

## Blockers and open questions

- **Linear not connected.** OAuth for the Linear MCP was started but not completed, so the Linear
  issue for T-008 was not moved or commented. Work is tracked on GitHub issue #24.
- **App footer (Codex/web):** the required DEM notice is the long text now in
  `docs/data/ATTRIBUTION.md`. The footer must use it before real terrain is shown.

## Proposals outside scope

- New issue for Codex: update the web footer attribution to `docs/data/ATTRIBUTION.md`.
- Add rasterio to the CI engine job so the one rasterio test also runs on Linux.
- T-013 (serve the Kresna tile through the API) can start: gate T-008 merged.

## Next three actions

1. [claude] T-010 CUDA equivalence test and recorded benchmark: much of it is covered by T-005.
   Check its brief and gate in SPRINT-QUEUE.md and Linear first (brief pending).
2. [codex] T-013: serve `data/landscapes/kresna` through the API (gate T-008 met). Update the footer
   attribution.
3. [maintainer] Finish the Linear connection for Claude Code (OAuth), then confirm the Linear ids for
   T-008 and the next items.

## Notes for the next session

- Rebuild the tile: `pip install -r scripts/data/requirements.txt`, then the command above. The cache
  needs network access only on the first run.
- Python on Windows cannot read Git Bash `/c/...` paths; use `C:/...`.
