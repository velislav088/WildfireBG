# The motion deck (T-091)

The defence deck is one offline HTML file, `dist-docs/deck.html`, built from this folder and from the
real engine's output on the Kresna tile. It needs no server and no network. The slide order and timing
are in [`outline.md`](outline.md); every slide's text and speaker notes are in
[`deck/copy.bg.json`](deck/copy.bg.json).

The deck describes model 0.3-provisional (`config/spread_model-0.3.yaml`), before the calibration. Since
15 December 2026 the live model is 0.4-calibrated ([`calibration.md`](../model/calibration.md)).

## Build it

You need the engine (CPU, and CUDA for the equivalence maps), the Kresna rasters in
`data/landscapes/kresna/` (`python scripts/data/make_bulgaria_landscape.py --tile kresna --out
data/landscapes/kresna`), Python with `scripts/docs/requirements.txt`, and `npm ci` in `web/` (Playwright).

```
python scripts/docs/bake_deck_data.py      # engine runs -> dist-docs/deck-data/ (about 30 s)
python scripts/docs/build_deck.py --pdf --frames   # deck.html, deck.pdf, deck-frames/ for the .pptx
python scripts/docs/build_pptx.py          # dist-docs/presentation.pptx (editable)
```

The bake runs the CUDA engine for the CPU/GPU slide. When no GPU is visible it keeps the equivalence
maps of the previous bake and marks them `"reused": true` in `meta.json`.

## Check it

```
python -m pytest scripts/docs/test_deck_facts.py scripts/docs/test_build_deck.py scripts/docs/test_bake_deck_data.py
node --test "docs/presentation/deck/test/*.test.js"
node scripts/docs/check_js_model.mjs       # the in-deck simulation against the engine
node scripts/docs/check_deck.mjs --perf    # offline walk, both themes, four screen sizes, 50 fps
```

`check_deck.mjs` blocks every network request, walks every build of every slide in light and dark at
1920 × 1080, 1280 × 720, 1280 × 800 and 1024 × 768, and fails on a console error, clipped text, a
second WebGL context or a frame rate under 50 fps. Screenshots go to `dist-docs/deck-shots/`.

## Present it

Open `dist-docs/deck.html` in Edge or Chrome on the presentation laptop, with the projector as a
second screen. Press **F** for full screen on the projector and **S** for the speaker view on the laptop.

| Key | Does |
|-----|------|
| → ↓ Space PageDown | Next build, then the next slide (a clicker works) |
| ← ↑ PageUp | Back |
| Home, End | First slide, last slide (the backups follow the thanks) |
| number, then Enter | Go to that slide |
| T | Light or dark theme |
| S | Speaker view: notes, next slide, time against the 9-minute budget |
| F | Full screen |
| B | Black screen |
| R | Replay the slide's last beat |
| D | The in-deck simulation (the fallback when the live app cannot run) |
| Esc | Close the simulation |

## Before the defence

- [ ] Rebuild from the latest `main` and run every check above on this laptop.
- [ ] On the real projector, try both themes and keep the one that reads better (T).
- [ ] Plug in the projector first, then open the deck and step through every slide once (Home, then →
      to the end, then Home): the first visit of a slide prepares its pictures, so the talk runs warm.
- [ ] After a reload (F5), press S: a deck opened from a file cannot reach its old speaker window, so S
      closes it and opens a new one.
- [ ] Rehearse twice with the speaker view (M-12).
- [ ] Copy `deck.html`, `deck.pdf` and `presentation.pptx` to the USB stick and the package folder.
