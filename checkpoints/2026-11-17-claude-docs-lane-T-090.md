# Checkpoint: 2026-11-17, claude, docs lane: merge of ADR-0023 and T-090

- **Agent:** claude (docs lane, with the manager role delegated on 12 November)
- **Session length:** one session
- **Sprint:** 1
- **Branch(es):** `docs/T-090-apply-time-scale`
- **PR(s):** #138 (merged), #144 (open, carries this file)

## Done this session

- Read the state from `origin/main`, the open pull requests, Linear and the runner API, not from the
  stale checkout (129 commits behind).
- **Merged #138** (ADR-0023, the approved time scale) as `8e14ae0`. Checks were green on its head
  `7ca18f3`. The independent re-review at `07d6cc6` (12-hour rule) had no blocking findings; the two
  later commits only add the T-090 brief and fix a space. The pull request touches `scripts/data/`, so
  the laptop runner had to be online: it was offline, and I started it
  (`start-wildfire-runner.cmd`, as in the GPU machines notes). It is online now.
- **Opened #144 for T-090** (WIL-136): `time_step_s` 12, model `0.3-provisional`, the engine test,
  the regenerated plausibility results (13 lines, as predicted), `test_time_scale.py` as the CTest test
  `time_scale`, and every document that called the step undefined or 60 s current, in English and
  Bulgarian (report, appendix, Q&A, outline, real-vs-simplified, demo, glossary, model documents,
  engine-interface unit sentence, `sim/README.md`).
- The key `m_per_min_at_nominal_step` of the results file is renamed `m_per_min_at_time_step_s` in
  `scripts/data/plausibility.py` and the file, so that a search for "nominal" finds no stale claim.

## Decisions made or changed

- None. ADR-0023 is applied as written. One choice inside it: the model version is
  `0.3-provisional`, with a row in the parameter history (ADR-0023 point 2 asks for a bump).

## Contracts touched

- `docs/engine-interface.md`: the unit sentence only, in the words of the amended ADR-0021 clause.
- `docs/api.md`: none
- `config/spread_model.yaml`: `time_step_s` 60 to 12, `model_version` 0.2 to 0.3-provisional. No
  schema change.

## Tests and checks

- Engine, MSVC Release, local: 72 of 72 CTest tests pass, including
  `FixtureLandscape.RunsEndToEndWithFixtureRequest` unchanged, `Config.InvalidConfigsAreExitTwo` with
  the new literal, and `time_scale`.
- `python scripts/data/test_time_scale.py`: 6 passed. `python scripts/data/time_scale.py` prints 12 s.
- `plausibility.py` re-run against the committed config: the diff of the results file is the 13 lines
  (header and twelve speed values); `implied_step_s` is unchanged.
- `node scripts/docs/build_pdf.mjs report`: 5 pages (limit 5). It needed a `web/node_modules` that has
  Playwright and the font; the main checkout's `node_modules` is too old, so I linked the one of the
  T-058 worktree for the build and removed the link.
- I did not run the CUDA tests locally. The GPU job does not run on pull requests (the workflow runs it only on pushes to `main`); it runs on the merge commit, with the laptop runner online.

## Blockers and open questions

- **#144 needs a review** (Codex, or an independent Claude session after 12 hours, so not before about
  19:00 on 17 November). It must merge before 27 November; due 19 November. T-053 must not show
  minutes before it merges.
- **The Bulgarian sentence of basis awaits the maintainer (M-10).** The English text is the one the
  re-review checked. The report converter prints HTML comments, so the note is in
  `docs/report/bg/numbers.md`, not in the report.
- **T-081 (Appendix 1 documentation) needs from the maintainer:** the town of the school and the
  mentor's position. M-22 (name and domain) is still Todo; T-081 can draft with a placeholder.
- #131 and #134 (web design system and home page) were not re-reviewed in this session. I did the
  merge and T-090 first; they are the next review for a pages or map session, with the
  `frontend-design` skill and `docs/reviews/2026-11-14-pr-131-134.md`.
- #133 and #135 are left to the deploy lane.

## Proposals outside scope

- `web/src/App.tsx:26` (a comment that says a step has no calibrated duration) and the T-037 brief
  (line 36, "never shows hours or minutes") still say the old rule. They belong to T-053 and T-037.
- The brief of T-060 (`agents/tasks/active/T-060-approximate-time-scale.md`) can move to
  `tasks/done/` now that #138 is merged; I leave it for the planning session.

## Next three actions

1. [claude, docs lane] WIL-136 T-090: get #144 reviewed (Codex, or the 12-hour rule), confirm the GPU
   job passes with the runner online, merge, move the brief to `tasks/done/`, set WIL-136 Done.
2. [claude, docs lane] WIL-119 T-081: Appendix 1 documentation. Ask the maintainer for the town and the
   mentor's position first. Then WIL-121 T-083 (deck), WIL-120 T-082 (brochure).
3. [claude, pages or map lane] review #131 and #134, then WIL-92 T-053 once #139 and #134 are merged
   and T-090 has merged.

## Notes for the next session

- Linear after the #138 merge: WIL-100 went to Done (right), WIL-136 stayed Todo until I moved it to
  In Progress, then In Review. Nothing needed restoring. Check again after #144 merges: the integration
  moves WIL-136 to Done, which is right then.
- In this harness a bash heredoc with an apostrophe fails; put multi-line text in files.
- The laptop runner is a console process (`Runner.Listener`). It stops when the laptop shuts down.
