# Checkpoint: 2026-11-09, claude, T-022 Figure 1 (architecture)

- **Agent:** claude
- **Session length:** short session, low budget
- **Sprint:** 2
- **Branch(es):** `docs/T-022-figure-architecture`
- **PR(s):** Figure 1 PR (Linear WIL-40)

## Done this session

- Read CLAUDE.md, `checkpoints/2026-11-09-claude-T-022-report-draft.md` and
  `agents/shared/linear-workflow.md`. Open Claude items in Linear: only WIL-40 In Progress.
- `docs/report/figures/architecture.svg`: Figure 1, referenced from section 3 of
  `docs/report/report.md`. Every box exists in the repository:
  - web app: `web/src`, API client `web/src/api/`;
  - API server: `api/wildfirebg_api/main.py`, run with uvicorn;
  - worker: `api/wildfirebg_api/worker.py`, a separate process, which calls the engine through
    `api/wildfirebg_api/engine.py` as a subprocess;
  - PostgreSQL 16 (runs and queue, `api/wildfirebg_api/queue.py`);
  - engine `wildfire-sim` (`sim/`), `--device cpu|cuda`;
  - files: `config/spread_model.yaml`, the landscapes directory (`WILDFIRE_LANDSCAPES_DIR`) and the
    runs directory (`WILDFIRE_RUNS_DIR`).

## Decisions made or changed

- None.

## Contracts touched

- None.

## Tests and checks

- The SVG parses as XML. The report link to it resolves.
- **Not visually rendered here:** no SVG renderer was available (cairosvg needs libcairo, missing on
  this machine). Label positions were checked by coordinates, and two overlaps were moved. The
  maintainer should look at it once on GitHub (PR "Files changed", rich diff) before the final report.

## Blockers and open questions

- Figure 2 (overlay screenshot) needs the running demo, after WIL-21 (T-017, PR #37) merges.
- Length waits on WIL-41 (M-08). Section 6 waits on WIL-36 (T-011), which waits on WIL-42 (M-09).

## Proposals outside scope

- None.

## Linear updates for the maintainer

Done directly in Linear (MCP connected):

- WIL-40: In Progress → In Review when the PR opened, then back to In Progress after the merge,
  because Figure 2 and the length are still open. Not set to Done. Comment with the PR link added.

## Where I stopped

After the Figure 1 PR. Not started: Figure 2, length tuning, WIL-36.

## Next three actions

1. [claude] WIL-40 T-022: Figure 2, an overlay screenshot on the Kresna tile, once WIL-21 (T-017, PR #37) is merged.
2. [maintainer] WIL-41 M-08: confirm the length and format, then [claude] WIL-40 tunes the length.
3. [maintainer] WIL-42 M-09: decide validation, which unblocks [claude] WIL-36 T-011.

## Notes for the next session

- The figure is hand-written SVG with text in a sans-serif font stack. Edit it as text. Keep it in
  step with `docs/architecture.md`.
