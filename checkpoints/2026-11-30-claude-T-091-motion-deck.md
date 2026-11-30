# Checkpoint: 2026-11-30, claude, T-091 motion deck

- **Agent:** claude
- **Session length:** two sessions, 29 and 30 November
- **Sprint:** 2
- **Branch(es):** `docs/T-091-motion-deck`
- **PR(s):** not opened yet (waits for the maintainer)

## Done this session

- With the maintainer, redesigned the defence deck: an offline, single-file HTML deck in Bulgarian whose
  animations are the real engine's output on the Kresna tile. Design and plan:
  `docs/superpowers/specs/2026-11-29-motion-deck-design.md`, `docs/superpowers/plans/2026-11-29-motion-deck.md`.
- `scripts/docs/bake_deck_data.py` runs the engine (CPU and CUDA) and writes the deck's data. It checks
  itself against the report: the Kresna equivalence case gives 58,210, 59,165 and 58,392 burned cells,
  maximum difference 0.
- Eleven slides and three backups (`docs/presentation/deck/`), light and dark (T), a speaker view (S),
  an in-deck simulation (D) running a browser copy of the model that is bit-identical with the CPU engine
  on 20 members (262,144 of 262,144 cells), `deck.pdf`, and `presentation.pptx` rebuilt with editable text.
- All slide text and speaker notes in `docs/presentation/deck/copy.bg.json`; `deck_facts.py` fails if a
  number is not in the report or a word calls output a forecast. `outline.md` follows the new order;
  `docs/presentation/README.md` says how to build, check and present.
- A private Claude Artifact copy: https://claude.ai/artifact/7R3quaaj645jHm1vMtXefo (not checked inside
  the viewer: the browser pane was not signed in).
- A whole-branch review by a fresh reviewer: no critical findings; three important ones and two re-graded
  minors were fixed with tests that failed first.

## Decisions made or changed

- The deck replaces the T-083 slides as the deck presented; the `.pptx` stays in the package (maintainer,
  29 November). Every ruling of the build is in the plan's ledger (not committed) and summarised in the PR.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- `python -m pytest scripts/docs`: 30 passed (1 skipped when no GPU is visible).
- `node --test "docs/presentation/deck/test/*.test.js"`: 16 passed.
- `node scripts/docs/check_js_model.mjs`: maximum difference 0.
- `node scripts/docs/check_deck.mjs --perf`: offline walk of every build in both themes at 1920 × 1080,
  1280 × 720, 1280 × 800 and 1024 × 768, at 50 fps or more.

## Blockers and open questions

- On 30 November the session could not see the GPU (`nvidia-smi`: insufficient permissions); the bake
  reused the CUDA maps of 29 November, marked `"reused": true`.
- Deferred minor findings of the review: the speaker window does not reconnect after F5 (the README says to
  press S again); a hand-typed hash `#/0.x` throws; the model slide reads its parameters from code; the
  facts check accepts "не само прогноза"; the simulation overlay ignores a theme change made from the
  speaker window; the speaker clock's interval outlives its window; the marker reads theme colours every frame.

## Proposals outside scope

- none

## Next three actions

1. [maintainer] Open `dist-docs/deck.html` on the presentation laptop with the projector, and the Artifact
   link, and say what to change.
2. [claude] Push the branch and open the PR (WIL-137) when the maintainer agrees.
3. [maintainer] Rehearse twice with the speaker view (M-12) and copy the three files to the USB stick.
