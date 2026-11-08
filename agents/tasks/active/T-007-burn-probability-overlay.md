# T-007: Burn-probability overlay

- **Status:** In review (fixture acceptance checks pass; real engine follows in T-006)
- **Owner:** agent:codex
- **Sprint:** 1 (prototype critical path)
- **Depends on:** T-003 merged. Can start before T-006 using a fixture file; final check needs T-006.
- **GitHub issue:** #14
- **Related ADRs:** ADR-0003, ADR-0005
- **Branch:** `feat/T-007-burn-probability-overlay`

## Goal

After a run succeeds, the map shows the burn-probability raster as a coloured overlay with a
legend and an opacity control. This is the visible result of the prototype.

## Scope

**In scope**

- `web/` only: fetch `burn_probability_url` from `GET /v1/runs/{id}/result`, decode the float32
  GeoTIFF in the browser with `geotiff.js` (MIT licence; note it in `web/README.md`), colour it,
  and show it as a Leaflet image overlay. Replace the placeholder overlay from T-003.
- A sequential colour ramp that works for colour-blind viewers (for example viridis-like), written
  once in `web/src/map/colorRamp.ts` with unit tests. Cells with probability 0 are fully transparent.
- A legend (0–100 %), an opacity slider, and the notice that the result is an educational
  estimate and not an operational forecast. All text through i18n keys.
- Unit tests for the colour ramp, the bounds calculation and the decoder with a tiny fixture
  (under 50 KB) in `web/src/test/fixtures/`.

**Out of scope**

- Any change to `api/`, `sim/`, or to `docs/api.md`.
- Bulgarian translations (T-012). Playwright tests (T-009).

## Acceptance criteria

- [ ] After a `succeeded` run, the overlay appears on the map, aligned with the grid described in the result's `grid` field.
- [ ] Probability 0 is transparent; 1 is the strongest colour; the legend matches the ramp.
- [ ] The opacity slider has a visible label, works with the keyboard, and keeps its value across runs.
- [ ] The educational-estimate notice is visible whenever the overlay is shown.
- [ ] Decoding errors and `engine_error` runs show a translated message, and the overlay is not drawn.
- [ ] `npm run lint`, `npm run typecheck`, `npm test -- --run` and `npm run build` pass. CI `web` job is green.

## How to test

```
cd web
npm test -- --run
npm run dev      # mocked API serves the fixture .tif until T-006 is merged
```

## Notes for the agent

- **Contract gap to flag.** `docs/api.md` gives `grid.origin` as a lat/lon, but not which corner of
  the grid it is. Assume it is the **north-west corner** (top-left corner of the top-left cell),
  with rows running south and columns running east. Compute the overlay bounds from `rows`,
  `cols` and `cell_size_m`, using about 111,320 m per degree of latitude and scaling longitude by
  the cosine of the latitude. Document the assumption in a code comment and in the checkpoint, and
  ask the maintainer to confirm or correct it. Do not edit `docs/api.md`.
- Also record in the checkpoint that `GET /v1/landscapes` has no extent, so the UI cannot show
  where a user may click. Propose adding `bounds` there. Do not implement a workaround.
- Do not store results or runs in localStorage.
