# Checkpoint: 2026-11-10, codex, T-018 review handoff

- **Agent:** codex
- **Sprint:** 1
- **Branch(es):** `fix/T-018-review-handoff` (based on PR #116 head `0479c2f`)
- **PR(s):** #116

## Done this session

- Targeted lane takeover of Claude's web mock and tests, authorized by the maintainer's
  request to continue completing the reviewed tasks. Preserved the live API and map behavior.
- Added the missing in-app mock landscape/result bounds. Both responses now use the same
  fixed north-west origin and 64-by-64 grid; moving the ignition no longer moves the result.
- Added an independent mock extent regression with two ignition locations.
- Added English and Bulgarian Playwright coverage that clicks a real map pixel outside the
  rendered rectangle, checks the translated alert, disabled submission, absent marker and
  zero POSTs, then selects an inside ignition, clears the alert and completes a run.

## Decisions made or changed

- None. The mock uses the existing local metres-to-degrees approximation in ADR-0014.

## Contracts touched

- `docs/engine-interface.md`: none.
- `docs/api.md`: none.
- `config/spread_model.yaml`: none.

## Tests and checks

- Waited for the benchmark workload to finish before installing or running web checks.
- `npm ci`: completed; reports 10 existing audit findings (8 moderate, 2 critical).
  No dependency or lockfile changes made.
- Red: `npm test -- --run src/test/api.test.ts` failed on the missing landscape bounds
  before the mock fix (1 failed, 5 passed). Green after the fix: 6 passed.
- `npm run lint`, `npm run typecheck`, `npm run check:locales`: passed; 90 translated keys.
- `npm test -- --run`: 47 passed across 9 files.
- Changed-source `npx prettier --check`: passed. `git diff --check`: passed.
- `npm run build` and `npm run check:budget`: passed; first-screen JavaScript 116.1 KiB
  gzip against 120 KiB.
- `npm run test:e2e`: all 34 Chromium tests passed, including both new translated flows.

## Blockers and open questions

- None for this correction. Root session handles pushing to #116, independent review, CI,
  merge and Linear updates.

## Proposals outside scope

- PR #117 needs its fixed unit-test ignition moved inside the T-018 bounds after integration,
  and the requested desktop/mobile light/dark screenshots. Kept that work out of this commit.

## Next three actions

1. [codex] [WIL-34 T-018] Push this correction to #116 and review its final diff and CI.
2. [codex] [WIL-34 T-018] Merge after authorization and green checks; apply task/Linear closeout.
3. [codex] [WIL-86 T-048] Integrate #117 after #116, reproduce and fix the combined test issue,
   and capture the requested screenshots.

## Notes for the next session

- This worker has not pushed, merged, switched to #117 or written to Linear.
- The lane owner should review this targeted takeover at the start of their next session.
