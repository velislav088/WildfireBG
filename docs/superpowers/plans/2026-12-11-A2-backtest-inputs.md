# A2, part 1: back-test v2 inputs and pre-registration

> **Superseded on 24 December 2026** by [`docs/model/backtest-v2-plan.md`](../../model/backtest-v2-plan.md).
> In particular, task 2 selected the detections with the observed scar. That is scoring data, so the frozen
> protocol uses the Kresna landscape tile instead.

**Goal:** Prepare every input of the second Кресна back-test and draft its pre-registration, without
running the engine. The protocol must be frozen before any run (ADR-0029, item 18).

**Spec:** `docs/decisions/ADR-0029-real-time-and-wind-series.md`, section 4, items 18 to 20. Linear
WIL-156 (A2).

**Data rule:** downloaded and derived data go under the git-ignored `data/raw/` and `data/cache/`.
Only scripts, their tests, docs and one small inputs manifest are committed. The FIRMS key is read
from `FIRMS_MAP_KEY` and never printed, saved or put in a saved URL.

## Tasks

1. **FIRMS detections** (`scripts/data/fetch_firms.py`, tests first). Download the archive
   (standard processing) detections of VIIRS S-NPP 375 m and MODIS for a box around the fire, 23
   August to 1 September 2017, in chunks the area API accepts. Keep every column. Redact the key
   from every error. Tests: URL building, key redaction, CSV parsing, day chunking, box filter.
2. **Time zero and ignition** (`scripts/data/backtest_v2_inputs.py`, tests first). Pick the earliest
   VIIRS overpass with a detection that belongs to this fire: inside, or within a stated distance of,
   the observed scar, and connected to the later detections of the fire. Record the overpass time
   (UTC), the detections and their `scan` × `track` footprints. Tests: footprint geometry, overpass
   grouping, selection against a scar polygon.
3. **Overpasses without detections.** Find a defensible method (NASA CMR granule metadata of the
   active-fire products, or orbital elements) and implement it only if it is simple.
4. **Wind** (`scripts/data/fetch_era5_wind.py`, tests first). Open-Meteo archive, ERA5 model only,
   10 m wind in m/s and UTC, at the ignition point. Convert to `wind_series` by item 19. Tests: the
   direction flip, the hour-to-entry rule, 48 versus 49 entries.
5. **Pre-fire fuels.** Let `make_bulgaria_landscape.py` read the 2016 epoch of the same land-cover
   product (same class table, same grid), build a pre-fire landscape under `data/cache/`, and compare
   class counts of 2016 and 2019, overall and inside the observed scar
   (`scripts/data/compare_fuel_epochs.py`). If 2016 cannot be obtained, stop and report.
6. **Inputs manifest:** source, URL without the key, retrieval date, licence, SHA-256 and the
   derived values, in one JSON file next to the Кресна landscape manifest.
7. **Docs:** `docs/data/sources.md`, `docs/data/ATTRIBUTION.md`, `scripts/data/README.md`, CTest
   registration of the new tests, `docs/testing.md`.
8. **Pre-registration draft:** `docs/model/backtest-v2-plan.md`, with proposed thresholds marked
   **[proposed]**.

## Checks before handing back

- every `scripts/data` test passes with the venv Python, as CTest runs them;
- ruff is clean on the new scripts;
- `python scripts/docs/testing_evidence.py --check` passes;
- the privacy check ends with `findings: 0`.
