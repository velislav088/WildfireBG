# Data sources

Every dataset used by the project is listed here with its licence and status. A source
is not used until its row is complete. Attribution text lives in `ATTRIBUTION.md`.

| ID | Dataset | Use | Licence / access | Status |
|----|---------|-----|------------------|--------|
| D1 | Copernicus DEM GLO-30 (30 m) | Elevation and slope | Free, open licence (Copernicus DEM licence). Public S3 bucket, no account needed. Excluded countries: Armenia and Azerbaijan (not in scope). | Selected. Verify the tile list for the test area before download. |
| D2 | Copernicus Global Land Cover, 100 m | Fuel-class mapping | Free and open access (Copernicus). | Selected. Native resolution is coarser than the 30 m grid; resampling must be documented. |
| D3 | CORINE Land Cover 2018 | Alternative land cover | Free, requires an EU login to download. | Backup. Better classes for Europe, extra friction to access. |
| D4 | Open-Meteo historical API (ERA5) | Wind and weather context | CC BY 4.0. Free for non-commercial use within the rate limits. | Selected for context. The MVP uses user-set wind, not historical wind. |
| D5 | Kresna Gorge 2017 burned area | Validation target | Published mapping: Gikov and Dimitrov (2019), Journal of the Bulgarian Geographical Society 40, 10–16, doi 10.3897/jbgs.2019.40.2. The perimeter itself is not yet obtained. | Open. Obtain the perimeter or reconstruct it from Sentinel-2 dNBR, then record the method here. |
| D6 | Sentinel-3 burnt area product (Europe) | Alternative validation | Access terms to be checked. | Candidate for D5. Unverified coverage of Kresna. |
| D7 | FireCCI51 burned area | Context: long-term fire statistics | ESA CCI; check licence before use. | Context only. Not used in the MVP. |

## Rules

- Raw data is never committed. Scripts in `scripts/data/` fetch it, and
  `data/manifest.json` pins a SHA-256 checksum for each file.
- Every derived landscape records its sources and checksums in its `manifest.json`.
- Each new source needs a row here and a line in `ATTRIBUTION.md` before it is used.

## Known gaps

- No verified fuel-model map for Bulgaria (a Bulgarian study mentions fuel types for a
  test area, not yet obtained). The land-cover-to-fuel mapping is therefore a documented
  assumption.
- The Kresna perimeter needs a source that is verified before any accuracy claim is made.
