# WIL-157: Second back-test fire from the EFFIS archive

- **Status:** Ready (optional: the maintainer decides whether to do it)
- **Owner:** agent:claude
- **Depends on:** WIL-174 (the method, the scorer and the first result)
- **Linear issue:** WIL-157
- **Related ADRs:** ADR-0029, section 4 (items 18 to 20)
- **Branch:** `feat/WIL-157-second-backtest-fire`

## Goal

One fire is one sample. The Kresna back-test v2 failed in forest with weak wind. A second Bulgarian fire,
tested in the same way, shows whether the model also fails elsewhere.

## Scope

**In scope**

- `docs/model/backtest-second-fire-candidates.md`: at least five fires in a table, the rule for the choice,
  and the choice.
- `docs/model/backtest-fire-2-plan.md`: the pre-registration, merged before any run.
- The inputs, the runs and a new part of `validation.md`.
- `scripts/data/`: a scorer that takes the fire as data. `backtest_v2.py` is frozen for Kresna, so copy
  or wrap it; do not change it.

**Out of scope**

- Any change of `config/spread_model.yaml`, the Kresna plan or the Kresna results.

## Acceptance criteria

- [ ] The rule for choosing the fire is written before looking at how the model could do on it.
- [ ] The fuel map is older than the fire. Land cover of epoch 2019 serves fires from 2020 on.
- [ ] The thresholds, scores and references of v2 are kept, or every change has a reason in the plan.
- [ ] The plan is on `main` before the first engine run, and all runs are reported.
- [ ] The repeat from a clean checkout gives the same counts.

## How to test

The tests of `scripts/data` pass, and `backtest_v2_diagnostics.py` shows the pattern for a second
calculation without the scorer.

## Notes for the agent

**Leads from an unfinished search on 11 December. Check every one again; none is verified.**

- EFFIS burnt areas by year, no key, layer `modis.ba.poly.<year>`:
  `https://maps.effis.emergency.copernicus.eu/effis?SERVICE=WFS&VERSION=1.0.0&REQUEST=GetFeature&TYPENAME=modis.ba.poly.2024&BBOX=22.3,41.2,28.7,44.3&SRSNAME=EPSG:4326&OUTPUTFORMAT=application/json;%20subtype=geojson`.
  Coordinates come as latitude, longitude. The licence still has to be read.
- Fires it listed (first date, area, municipality, main cover by EFFIS):

| First date | Area, ha | Place | Main cover |
|---|---|---|---|
| 2024-07-13 | 8,124 | Svilengrad | farmland 52 %, other natural 19 % |
| 2025-07-26 | 7,848 | Elhovo | farmland 42 %, other natural 27 % |
| 2025-07-25 | 3,261 | Strumyani | mixed forest 44 %, conifer 24 % |
| 2025-07-21 | 3,067 | Kostinbrod | other natural 77 % (probably grass) |
| 2020-08-08 | 2,202 | Topolovgrad | other natural 48 %, farmland 35 % |
| 2023-09-02 | 1,968 | Topolovgrad | other natural 60 %, farmland 27 % |

- A grass fire asks what Kresna could not: how the model does where it spreads fast. Strumyani is close to
  Kresna in place and cover, so it asks whether the failure repeats.
- EFFIS perimeters are of all burned land, sometimes of several fires. Two fires of the same days can merge
  into one shape.
- The test code must never score the real observations before the merge. On Kresna that happened by
  accident. Use made-up observations from the start.
- The Kresna v2 runs took 4 to 34 s of engine time each on CUDA. Another fire can differ; measure on synthetic
  terrain, not on the real inputs.

## Done when

`agents/shared/definition-of-done.md` holds, `validation.md` has the second fire beside the first, and Codex
has reviewed the plan and the results.
