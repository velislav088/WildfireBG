# Checkpoint: 2026-11-10, claude, T-048 simulation length

- **Agent:** claude
- **Sprint:** 1
- **Branch(es):** `feat/T-048-simulation-length-control`
- **PR(s):** see WIL-86. Related and open: #115 (ADR-0021, T-051 step 1), #116 (T-018 web half)

## Done this session

- The app has a "Simulation length" control with exactly three choices (Short 100, Standard 400 default, Long 1000 steps), a note for Long, a command-menu entry per choice, and the steps in the run summary. The value is sent as `max_steps`. Labels say steps only, never minutes.
- `docs/demo.md` scenario 3 now uses the control; the "duration control" decision entry is removed.
- The T-021 Tab-order test now includes the length radio group (one tab stop).

## Decisions made or changed

- none. No contract change: `max_steps` already existed (limit 1000).

## Contracts touched

- `docs/api.md`, `docs/engine-interface.md`, `config/spread_model.yaml`: none.

## Tests and checks

- `npm run lint`, `check:locales` (99 keys), `typecheck`, `npm test -- --run` (49 passed), `build`, `check:budget` (116.2 of 120 KiB), `npx playwright test` (all passed, including the new flow and the updated accessibility test).
- Screenshots of the control were not taken: the local preview server would not start in this session. The 360 px layout and 44 px target checks in Playwright cover it. The maintainer can look at the PR build or run `npm run dev`.

## Blockers and open questions

- Maintainer: approve #115 (ADR-0021).
- This branch is based on `main` before #116 (T-018 web). Both touch `web/src/App.tsx`; whichever merges second may need a small rebase.

## Proposals outside scope

- None.

## Next three actions

1. [maintainer] [WIL-89, WIL-34, WIL-86] Approve #115; merge #116 and this PR.
2. [claude] [WIL-45 T-011b] Kresna comparison; then WIL-87 T-049.
3. [claude] [WIL-89 T-051] Step 2 (engine) after #115 is approved and the laptop runner is online.
