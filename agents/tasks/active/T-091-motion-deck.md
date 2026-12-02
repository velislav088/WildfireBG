# T-091: Motion deck for the defence

- **Status:** In progress
- **Owner:** agent:claude (docs lane)
- **Sprint:** 2
- **Linear issue:** WIL-137
- **Branch:** `docs/T-091-motion-deck`
- **Design:** [`docs/superpowers/specs/2026-11-29-motion-deck-design.md`](../../../docs/superpowers/specs/2026-11-29-motion-deck-design.md)
- **Plan:** [`docs/superpowers/plans/2026-11-29-motion-deck.md`](../../../docs/superpowers/plans/2026-11-29-motion-deck.md)

## Goal

The defence lasts 15 minutes including questions (about 9 minutes of talk and live demo). The
maintainer asked on 29 November for a complete redesign of the deck of T-083: a Bulgarian HTML deck,
presented offline from his laptop, whose animations are the real engine's output on the Kresna tile,
in the visual language of `web/DESIGN.md`.

## Scope

- `scripts/docs/bake_deck_data.py`: runs `wildfire-sim` (CPU and CUDA) and writes compact data to
  `dist-docs/deck-data/` (not committed).
- `scripts/docs/build_deck.py`: one offline file, `dist-docs/deck.html`, and its PDF.
- `scripts/docs/deck_facts.py`: every number on a slide is in the report; banned words.
- `scripts/docs/check_deck.mjs`: an offline Playwright walk of every build in both themes.
- `docs/presentation/deck/`: the runtime, the rendering library, eleven slides and three backups, the
  copy and notes in `copy.bg.json`, a speaker view, an in-deck simulation.
- `docs/presentation/outline.md` in the new order and `docs/presentation/README.md`.
- `scripts/docs/build_pptx.py` rebuilt from the new copy.
- No change to `web/`, `api/`, `sim/`, `config/` or CI.

## Acceptance criteria

- [ ] `dist-docs/deck.html` opens from disk with every network request blocked and walks every build
      in light and dark at 1920 × 1080, 1280 × 720, 1280 × 800 and 1024 × 768 without a console error.
- [ ] The facts test passes: every number written on a slide or in the notes is in the report.
- [ ] Animations run at 50 fps or more on the presentation laptop.
- [ ] A private Artifact copy and `deck.pdf` exist.
- [ ] Done by 2 December. If short of time, drop the `.pptx` rebuild first, then the speaker view,
      then the in-deck simulation.

## How to build

See `docs/presentation/README.md`.
