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
