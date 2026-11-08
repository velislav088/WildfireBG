# T-004: Synthetic landscape generator for tests and demo

- **Status:** Done (PR #20)
- **Owner:** agent:claude
- **Sprint:** 0
- **Depends on:** T-001 raster I/O decision (ADR-0012) for the writer; can start with the manifest and data arrays
- **GitHub issue:** see Project board, T-004
- **Related ADRs:** ADR-0004
- **Branch:** `feat/T-004-synthetic-landscape`

## Goal

A deterministic generator that creates a small, realistic-looking synthetic landscape:
elevation hills, a fuel-class map with patches of grass, shrub, forest and non-burnable cover,
and a `manifest.json`. It is used by engine tests (T-001), the API fake data (T-002), and the
first demo before real Bulgarian data is processed.

## Scope

**In scope**

- `scripts/data/make_synthetic_landscape.py` (Python 3.12, numpy, and the raster writer chosen in ADR-0012).
- `sim/tests/fixtures/landscape_small/` (64×64) and `data/synthetic/synthetic-01/` (512×512, generated, not committed if large; the manifest pins the checksum).
- A test that the generator is deterministic for a given seed.

**Out of scope**

- Any real data download. Real landscapes come in Sprint 2.
- Changes to the landscape format in `docs/engine-interface.md`.

## Acceptance criteria

- [x] `python scripts/data/make_synthetic_landscape.py --seed 7 --size 512 --out data/synthetic/synthetic-01` produces `elevation.tif`, `fuel.tif` and `manifest.json` matching the engine interface.
- [x] The same seed produces byte-identical files on the same platform (test with checksums).
- [x] `manifest.json` records the generator version, seed, grid, cell size (30 m), sources (`synthetic`), and SHA-256 checksums of both rasters.
- [x] Fuel codes only use the classes in `config/spread_model.yaml` (0 to 4).
- [x] Elevation is in metres, float32, with a plausible range (for example 0–600 m) and some slope.
- [x] The 64×64 fixture is committed. The 512×512 landscape is not committed; a script regenerates it.
- [x] Documented in `docs/data/sources.md` as a synthetic source (row S0) with its licence (project GPL-3.0-or-later).

## How to test

```
python scripts/data/make_synthetic_landscape.py --seed 7 --size 64 --out sim/tests/fixtures/landscape_small
python scripts/data/make_synthetic_landscape.py --seed 7 --size 64 --out /tmp/check   # repeat: checksums must match
```

## Notes for the agent

- Use simple, documented noise (for example, a seeded sum of sines or a value-noise grid) so
  the result is explainable to judges. Avoid external noise libraries unless they are GPL-compatible and recorded.
- Land-cover classes are assigned from elevation and a second noise field, with a rule written in the docstring.
- Keep the generator under 300 lines. It is a demo tool, not a model.
