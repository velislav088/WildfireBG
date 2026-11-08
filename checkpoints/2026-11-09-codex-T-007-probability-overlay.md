# Checkpoint: 2026-11-09, codex, T-007 probability overlay

- **Agent:** codex
- **Session length:** fixture overlay implementation and review
- **Sprint:** 1
- **Branch(es):** `feat/T-007-burn-probability-overlay`
- **PR(s):** this branch's PR; T-003 merged as #21, issue #3 closed

## Done this session

- Replaced the preview rectangle with a decoded float32 GeoTIFF image overlay.
- Added a shared viridis-like ramp, 0–100% legend, explicit zero-transparent swatch,
  retained keyboard opacity control and a notice on the map while a result is shown.
- Binary fetching stays in src/api; aborted or replaced runs cannot publish stale
  decoder results. Invalid files/data/dimensions yield translated engine_error.
- Added a 16,758-byte synthetic fixture; no real engine required for web tests.
- Independent review found no important implementation bug. README/licence and
  browser evidence completion items are addressed here and in web/README.md.
- Moved T-003's merged brief to done and checked its acceptance criteria against
  recorded browser checks and green CI.

## Decisions made or changed

- Maintainer confirmed in chat that grid.origin is the north-west outer corner,
  rows south and columns east. Both the API lifecycle test and web bounds test pin
  this interpretation. Contracts were not edited.
- Use the brief's local metres-to-degrees approximation (111,320 m/latitude degree,
  cosine-scaled longitude), not exact source-CRS reprojection.

## Contracts touched

- `docs/engine-interface.md`: none.
- `docs/api.md`: none; confirmed corner interpretation above.
- `config/spread_model.yaml`: none.

## Tests and checks

- npm run lint, npm run typecheck, npm test -- --run, npm run build: pass;
  24 Vitest tests. Fixture asset 16.76 KB, primary JS 392.26 KB / 122.87 KB gzip.
- New App overlay tests failed before UI implementation; the low-positive legend
  colour regression failed before the legend fix. Full suite now passes.
- Actual Chromium map QA: 64x64 decoded image displayed, ArrowLeft changed opacity
  0.75 to 0.70, image opacity changed to 0.7, and a second run retained 0.70.
- Legend and on-map educational notice visible. Mobile scrollWidth=360 and
  innerWidth=360; no page errors. Inspected desktop screenshot.
- Local QA screenshots: C:/Users/Gigabyte/Projects/WildfireBG/api/.venv/browser-qa/
  t007-desktop.png and t007-mobile.png (ignored test artifacts).
- geotiff package licence verified as MIT and recorded in web/README.md.
- CI web job must pass before merge. Final real-engine check follows in T-006.

### Acceptance evidence

| Criterion | Test/check |
| --- | --- |
| Succeeded run displays grid-aligned overlay | App successful overlay test, decoder bounds equality, NW bounds formula test; actual browser image |
| Zero transparent, one strongest, legend matches | ramp tests at 0/0.5/1; decoded first/centre pixels; regression for low-positive legend colour and separate zero swatch |
| Labelled keyboard opacity, retained across runs | App replacement-run test; browser ArrowLeft 0.75→0.70 and second-run check |
| Visible educational notice | actual browser on-map notice and screenshot; same translated notice as sidebar |
| Decode and engine failures translated, no layer | App corrupt-buffer and failed-engine tests; decoder invalid/mismatched-file tests |
| Four checks and CI web | local commands pass above; verify CI before merge |

## Blockers and open questions

- T-006 gates are all met: T-001 #18, T-002 #19 and T-004 #20 merged. No engine gate
  remains; implement the adapter immediately after this fixture overlay merges.

## Proposals outside scope

- GET /v1/landscapes has no extent. Propose a future contract bounds field so the
  UI can show where users may click. No workaround or contract edit implemented.

## Next three actions

1. [codex] T-006: after T-007 green CI/merge, move brief to done, reread queue,
   implement the real CLI adapter, and verify real output in this overlay.
2. [codex] T-006: tell the maintainer immediately when the map works with real CPU
   output; record run id, fixture, binary and test/check evidence.
3. [codex] T-009: after T-006, reread SPRINT-QUEUE.md; brief is currently pending.
   Stop and tell the maintainer if it is still missing.

## Notes for the next session

- User explicitly prioritised T-007 before T-006; this follows that prototype order.
- CPU executable prepared without sim source edits at
  C:/Users/Gigabyte/Projects/WildfireBG/api/.venv/engine-build/Release/wildfire-sim.exe.
- Web worktree remains C:/Users/Gigabyte/Projects/WildfireBG-web.
