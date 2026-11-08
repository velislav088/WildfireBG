# ADR-0012: Raster I/O: minimal GeoTIFF reader and writer

- **Status:** Accepted (maintainer decision, 8 November 2026)
- **Date:** 2026-11-08
- **Deciders:** velislav088
- **Related:** ADR-0003 (stack), ADR-0008 (CPU reference first), issue #5, tasks T-001 and T-004

## Context

The engine contract (`docs/engine-interface.md`) requires GeoTIFF for three files: `elevation.tif`
(float32), `fuel.tif` (uint8) and `burn_probability.tif` (float32). The engine is C++17 and must build
on Windows (MSVC) and Linux. We need to read and write these files without adding a heavy dependency
to the first working version.

## Options considered

1. **GDAL (C++ API).** Full format support and projection handling. On Windows it needs vcpkg or conda
   and a long build; it adds a large dependency to CI and to the CUDA build.
2. **Minimal GeoTIFF reader and writer, in-house.** Supports only what the contract needs: single band,
   uncompressed, strip-based, float32 and uint8, one fixed geotransform (origin, pixel size) and a fixed
   projection tag. Under about 400 lines with tests.

## Decision

Option 2. The engine writes and reads only the subset the contract defines. Anything outside that subset
is rejected with exit code 3 (landscape error) or 5 (internal error), as `docs/engine-interface.md` states.

## Consequences

- No GDAL in CI, on Windows or in the CUDA build. Build stays simple for the competition.
- Files written by the engine must open in QGIS and GDAL-based tools. T-001 must include a check with
  `gdalinfo` on one output file (run manually, not in CI).
- If a landscape file uses a feature outside the subset (compression, tiles, multiple bands), the
  engine rejects it. The data pipeline (T-008) must write files inside the subset, and its script must
  check this.
- Replacing the reader with GDAL later is possible behind the same internal interface, with a new ADR.
