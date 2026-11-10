# Checkpoint: 2026-11-10, codex, T-048 review handoff

- **Agent:** codex
- **Sprint:** 1
- **Branch(es):** `fix/T-048-review-handoff`
- **PR(s):** #117

## Done this session

- Targeted lane takeover authorized by the maintainer's request to complete reviewed tasks.
  Integrated PR #116 and current main/T-051 through `3dacb9a` into the original #117 branch;
  merge commit `8917875`. No conflicts or unrelated feature changes.
- Reproduced the combined unit-test failure: the length test clicked outside the newly
  enforced landscape extent. Changed only its test ignition to the inside point 42.74, 25.46.
- Captured the requested control screenshots and found Bulgarian Standard overflowing its
  radio card. Added `overflow-wrap: anywhere` to the option name, preserving the three
  equal-width choices, target sizes, values and translations.
- Added real browser text-containment checks to the existing simulation-length flow and
  screenshot capture. No tests inspect source text or CSS declarations.
- Regenerated and visually inspected all eight final screenshots: 1280 px desktop and 360 px
  mobile, English and Bulgarian, light and dark, with Long selected and its note visible.
  Files and reproduction instructions: `docs/demo/screenshots/T-048/README.md`.

## Decisions made or changed

- None. Screenshot captures use the existing HTTP mock and transparent map tiles, making
  control review reproducible without network or a running engine.

## Contracts touched

- `docs/engine-interface.md`: none.
- `docs/api.md`: none.
- `config/spread_model.yaml`: none.

## Tests and checks

- Red: combined `length.test.tsx` had 4 failed submission cases and 3 passed; the rendered
  alert showed ignition outside the landscape and Run stayed disabled. After the test-point
  fix, all 7 length tests pass.
- Red: browser name-containment assertion failed for Bulgarian Standard at both desktop
  1280 px and mobile 360 px before the CSS fix. Green with the one-line wrapping fix:
  all eight capture tests pass.
- Final `npm run lint`, `npm run typecheck`, `npm run check:locales`: passed (99 keys).
- Final `npm test -- --run`: 54 passed across 10 files.
- Final `npm run build`, `npm run check:budget`: passed, 116.5 KiB gzip / 120 KiB.
- Final `npm run test:e2e`: 36 Chromium tests passed, including both translated length flows
  and outside-click recovery coverage from #116.
- `npx playwright test -c playwright.screens.config.ts length.screens.ts`: 8 passed.
- Changed-source Prettier and `git diff --check`: passed.
- The final formatting change only reflowed the browser assertion; captured application CSS
  and behavior are unchanged from the eight final screenshots.

## Blockers and open questions

- Root session handles #116 merge, inclusion of its CI validation commit, final #117 push,
  independent review, CI, merge and Linear updates. This worker has not pushed or merged.

## Proposals outside scope

- None. Preserved all T-051 source and contract work imported from main.

## Next three actions

1. [codex] [WIL-86 T-048] Incorporate the final #116 main ancestry after its merge.
2. [codex] [WIL-86 T-048] Review the #117 diff/screenshots and push for fresh CI.
3. [codex] [WIL-86 T-048] Merge after authorization and green checks; close the task and Linear.

## Notes for the next session

- Screenshot names are `{en,bg}-{desktop,mobile}-{light,dark}.png` under
  `docs/demo/screenshots/T-048/`. The capture script is `web/e2e/screens/length.screens.ts`.
- The lane owner should review the targeted takeover at the start of their next session.
