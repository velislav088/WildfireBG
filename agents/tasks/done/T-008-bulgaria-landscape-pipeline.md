# T-008: Bulgaria landscape pipeline (Kresna tile)

- **Status:** Done (see PR)
- **Owner:** agent:claude
- **Sprint:** 1
- **Depends on:** T-004 merged (done). Independent of T-005; do it after T-005 unless the maintainer reorders.
- **GitHub issue:** #24
- **Related ADRs:** ADR-0012; data rules in `docs/data/sources.md`
- **Branch:** `feat/T-008-bulgaria-landscape-pipeline`

## Goal

A reproducible script that builds one real landscape of Bulgaria in the engine's landscape format: elevation from
the Copernicus DEM and fuel classes from Copernicus land cover. The first tile covers the Kresna Gorge area, the
location of the August 2017 fire that T-011 will use for validation. After this task, a user can run a simulation
on real terrain.

## Scope

**In scope**

- `scripts/data/make_bulgaria_landscape.py` and a `data/manifest.json` (source checksums), with a
  `scripts/data/README.md` section.
- Fetching D1 (Copernicus DEM GLO-30, public S3, no account) and D2 (Copernicus Global Land Cover 100 m, version
  and download location to be chosen and recorded) for a 512 x 512 window of 30 m cells around the Kresna Gorge.
  Choose the centre and record the coordinates.
- Reprojecting to the UTM zone that contains the tile (Kresna is near 23 degrees east, so check the zone: it is
  EPSG:32634, not 32635), and writing `elevation.tif`, `fuel.tif` and `manifest.json` in the ADR-0012 GeoTIFF subset
  (single band, uncompressed strips, float32 and uint8). The engine must read them with checksum verification on.
- Python tools for this script may include `rasterio` (GDAL). ADR-0012 limits the engine only, not the data scripts.
  Record the dependency in `scripts/data/requirements.txt`.
- Updating `docs/data/sources.md` (rows D1 and D2 to "In use", with the versions, URLs and retrieval date) and
  checking `docs/data/ATTRIBUTION.md` against the current licence terms.

**Out of scope**

- The Kresna burned-area perimeter and validation (D5, T-011).
- Serving the landscape through the API (T-013) and any `api/` or `web/` change.
- Committing rasters. Only `manifest.json` files and the script are committed. `data/cache/` and the built
  rasters stay out of git.

## Acceptance criteria

- [x] `python scripts/data/make_bulgaria_landscape.py --tile kresna --out data/landscapes/kresna` downloads (or reuses
  the cache), builds the three files, and prints a summary: tile bounds in lat/lon and UTM, the fraction of each
  fuel class, and the elevation range.
- [x] Re-running gives byte-identical output on the same platform. Source files are cached under `data/cache/`
  (ignored by git), and their SHA-256 values are pinned in `data/manifest.json`. A changed source fails loudly.
- [x] `wildfire-sim run` accepts the tile with checksum verification on, from a burnable ignition cell, and writes a
  non-trivial `burn_probability.tif`. The test is a documented manual check with the command and output in the PR.
- [x] The land-cover to fuel-class mapping is a table in the script and in `docs/data/sources.md`, marked as an
  assumption. Proposed starting point for the Copernicus classes: shrubs (20) to 2 (shrub); herbaceous vegetation
  (30) to 1 (grass); cropland (40) to 4 (cropland_low); all forest classes (111 to 116, 121 to 126) to 3 (forest);
  urban (50), bare (60), snow and ice (70), water (80), wetland (90), moss and lichen (100) and ocean (200) to 0
  (non-burnable). Change it only with a reason written down.
- [x] The resampling is documented: the 100 m land cover is resampled to 30 m by nearest neighbour, so the fuel map
  has an effective resolution of 100 m. The DEM is resampled bilinearly. The script says so in its docstring and in
  `docs/data/sources.md`.
- [x] Unit tests need no network: the class mapping, the window and bounds calculation, and the GeoTIFF subset
  written by the script (read back with the engine's reader through a small CTest or a Python check on the TIFF
  tags).
- [x] The tile `manifest.json` lists its sources (name, version, URL, retrieval date, SHA-256), the CRS, the grid and
  the cell size. The tile id is `kresna`, and the landscape name is "Kresna Gorge".
- [x] `docs/data/sources.md` and `scripts/data/README.md` are updated. CI is green.

## How to test

```
pip install -r scripts/data/requirements.txt
python scripts/data/make_bulgaria_landscape.py --tile kresna --out data/landscapes/kresna
./sim/build/wildfire-sim run --config config/spread_model.yaml --request <request.json> \
    --landscape data/landscapes/kresna --out <empty dir>
```

## Notes for the agent

- Check the real access terms of each source before downloading, and record what you found. If D2 needs an account,
  or the licence differs from what `docs/data/sources.md` says, stop and tell the maintainer. Do not work around it.
- If the pinned URLs are not reachable from the machine you work on, say so in the checkpoint and stop. The
  maintainer will decide where to run it.
- Do not invent a Bulgarian fuel map. The mapping above is an assumption, and the documentation says so.
