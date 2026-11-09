# Checkpoint: 2026-11-09, claude, prototype demo finished and evidenced

- **Agent:** claude, working in Codex areas (`api/`, `web/`, `scripts/dev/`, `.github/workflows/`)
  under the maintainer's one-time authorisation (Codex out of usage)
- **Session length:** one long session
- **Sprint:** 0 to 2 (prototype close-out)
- **Branch(es):** `ci/WIL-63-gpu-runner-gate`, `feat/WIL-64-footer-attribution`,
  `feat/T-013-serve-kresna-tile`, `docs/M-07-demo-evidence`, `docs/M-07-session-checkpoint`
- **PR(s):** #39 (WIL-63), #40 (WIL-64), #41 (WIL-38), #42 (WIL-40, evidence for WIL-22), this one

## Done this session

- WIL-63, #39: the GPU job runs only when the repository variable `GPU_RUNNER_ENABLED` is `true`.
  Documented in `docs/runbook.md` ("GPU tests in CI"). Main CI now completes.
- WIL-21 (T-017, #37 merged earlier): Done after main CI went green.
- WIL-64 (new, Codex, Urgent), #40: the footer shows the exact "Text for the app footer" from
  `docs/data/ATTRIBUTION.md`. `web/src/test/footer.test.tsx` compares the rendered footer with the
  document.
- WIL-38 (T-013), #41: `GET /v1/landscapes` lists Kresna next to synthetic-01, from
  `WILDFIRE_EXTRA_LANDSCAPES_DIRS` (the local stack passes the repository's `data/landscapes`).
  Unbuilt tiles (manifest without both rasters) are skipped, so the API starts without the build.
  Each item has a north-west `origin`. The web selector recentres the map on the chosen tile and
  clears the ignition. Tests use a 4x4 fixture tile.
- WIL-40 / WIL-22, #42: browser evidence in `docs/demo/README.md`, screenshots in
  `docs/demo/screenshots/`, Figure 2 at `docs/report/figures/figure-2-overlay.png`, referenced in
  report section 3. Script: `scripts/dev/demo_evidence.py`. The runbook no longer says to zoom by hand.

## Decisions made or changed

- ADR-0014 (new, accepted by the maintainer in this session): `origin` is the NW corner of the
  top-left cell; each landscapes item carries it. `bounds` is not decided (WIL-25, WIL-34).
- Maintainer: bounds (WIL-34) are not needed for the prototype; WIL-34 is no longer a blocker of WIL-38.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: additive `origin` field on `GET /v1/landscapes` items (ADR-0014, approved)
- `config/spread_model.yaml`: none

## Tests and checks

- Main CI after every merge: runs 42544469156, 42544863465, 42546412755, 42547192848. All green;
  GPU skipped by design.
- Local: API `pytest` 74 passed, 3 skipped (Windows, Python 3.14); `ruff check` api and
  scripts/dev clean. Web: lint, typecheck, `vitest` 29 passed, build.
- Demo (fresh clone of main at 32b1be8, runbook as written, alternate ports 18200/15373/15633;
  Playwright Chromium; CPU engine 0.2.0; 500 members; 400 steps; wind 6 m/s toward 225°):

| Scenario | Run id | Landscape | Device | Wall time | Engine | Overlay |
|---|---|---|---|---|---|---|
| a. desktop | run_62208f26326f4a36b04ad49b211cdf79 | synthetic-01 | cpu | 13.7 s | 7.01 s | yes |
| b. desktop, forest | run_735b542547d9461e977e184c955af621 | kresna | cpu | 8.5 s | 6.89 s | yes |
| c. outside | rejected, 422 | kresna | n/a | 0.08 s | n/a | translated error |
| d. 360 px phone | run_9913f8337bf247469b313ca4864ca877 | synthetic-01 | cpu | 8.5 s | 6.96 s | yes |
| CUDA attempt | run_bfdccabc590c4129a7628ce147e855b5 | kresna | cpu | 13.6 s | 7.13 s | yes |

- Runbook timings: prerequisites 120 s, Kresna build 28 s, `start` 13 s.

## Blockers and open questions

- CUDA from the app: not possible on main. The adapter ignores `WILDFIRE_ENGINE_DEVICE` (WIL-29,
  Codex, In Progress with uncommitted work in `C:/Users/Gigabyte/Projects/WildfireBG`, untouched)
  and the runbook builds a CPU-only engine.
- Old main runs queued under the previous workflow (42533848622, 42533737389, 42533218106,
  42532599897 and earlier) were left alone; GitHub drops them, or cancel them by hand.
- The overlay placement is axis-aligned from the NW corner; on the UTM 34N Kresna grid that is
  about 1.4° off true north, up to a few hundred metres at the far edges. Needs WIL-34.
- M-07 step 2 asks for wind toward the east. This session used the app default, 225°, because the
  task said only "6 m/s". The maintainer's own review can try east.

## Proposals outside scope

- None filed. Candidate for WIL-34: draw the overlay from exact projected bounds.

## Linear updates for the maintainer

Done directly in Linear (MCP connected):

- WIL-63: Backlog → In Progress → In Review → Done, comments with PR #39 and the main run.
- WIL-21: In Review → Done, comment.
- WIL-64: created (Codex, web, Urgent) → In Review → Done, comments.
- WIL-38: WIL-34 removed as a blocker, comment why; In Progress → In Review → Done, comments.
- WIL-25: comment recording the partial decision (origin approved, bounds open). State unchanged.
- WIL-40: comment (Figure 2 added). Stays In Progress for length (WIL-41).
- WIL-22: evidence comment. The GitHub integration moved it to Done on the #42 merge; set back
  to Todo with a comment. The maintainer closes it.

## Next three actions

1. [maintainer] WIL-22 M-07: review `docs/demo/README.md` and the screenshots, try wind toward
   east, file problems as issues, close M-07.
2. [codex] WIL-29 T-019: finish device selection; then rerun
   `scripts/dev/demo_evidence.py --scenarios kresna` with `WILDFIRE_ENGINE_DEVICE=cuda` and a CUDA
   build, and add the row to `docs/demo/README.md`.
3. [maintainer] WIL-25 M-05: decide `bounds`, which unblocks [codex] WIL-34 T-018 (exact overlay
   placement, rectangle on the map).

## Notes for the next session

- Worktree `C:/Users/Gigabyte/Projects/WildfireBG-ci63` has its own `api/.venv` (Python 3.14),
  built engine and Kresna tile; clone `C:/Users/Gigabyte/Projects/WildfireBG-M07-demo` is the clean
  runbook clone with its `.env`. Both stacks are stopped. The prototype on ports 8000/5173 belongs to
  other checkouts and was not touched.
- Avoid naming maintainer issues in PR bodies: the GitHub integration moves them on merge.
