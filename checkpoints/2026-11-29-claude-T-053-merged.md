# Checkpoint: 2026-11-29, claude, T-053 merged after two reviews

- **Agent:** claude
- **Session length:** about 3 hours
- **Sprint:** 2
- **Branch(es):** `feat/T-053-spread-animation`, `fix/e2e-breakpoint-race`, `docs/T-053-close`
- **PR(s):** #153 (merged), #154 (merged), this one

## Done this session

- **#154 (T-053, the time slider)** merged on the maintainer's explicit instruction, as an exception
  to the feature freeze of 27 November (`agents/README.md` allows only fixes after it; recorded on
  the PR and on WIL-92).
- Two reviews: Codex (codex-cli 0.172.0, `codex exec` in a read-only sandbox on a clean worktree,
  posted word for word on the PRs) and an independent Claude subagent given only the PRs. Every
  finding is fixed or answered on the PRs. Fixes: the moment text is no longer an `<output>` (it
  was a second live region announcing every frame); the control is keyed to the run, so Undo cannot
  carry playback over (new e2e test, fails without the key); the map frame uses the rounded step;
  Play until something has played; one playback loop at a time; at most one chart point per
  pixel column; the area value no longer wraps its unit.
- **#153** merged under the agent rule (a fix). The breakpoint test now waits until the map
  container keeps its size for two frames, presses Enter once and requires the first point to be
  inside. 50 of 50 runs pass; with the resize handling disabled both directions fail.
- Checked on the real local stack (Kresna, CUDA engine via `demo.ps1`): run 2 to 5 s, playback
  through the run in about 10 s, no page errors, desktop and phone width.
- This PR: the brief moves to `tasks/done/`; the reports state the slider and the new test counts
  (Vitest 120, Playwright 73); the Bulgarian report stays at 5 pages.

## Decisions made or changed

- The maintainer's exception to the feature freeze for #154 (29 November).

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- `npm run lint`, `typecheck`, `npx vitest run` (120), build, budget (map 119.8 KiB of 120),
  `CI=1 npx playwright test` (73). Hosted CI green on #154 at 03d47ab and on #153 at b1cf827.

## Blockers and open questions

- Not checked for T-053: Lighthouse, Safari.
- Remaining product behaviour from the review of #153: Enter in the first fraction of a second
  after crossing the breakpoint can give a spurious "outside the landscape" error
  (`unobscuredCentre` uses Leaflet's cached size with the live panel width). Not a demo risk.
- The map's first-screen JavaScript is at 119.8 KiB of the 120 KiB budget.

## Proposals outside scope

- none

## Next three actions

1. [claude] Rebuild the submission package from `main` and replace the files in the Drive folder.
2. [claude] Test the offline demo on the laptop, then rework the deck notes and run a mock defence.
3. [maintainer] Edit the deck in his own words (M-12); print the paper folder.
