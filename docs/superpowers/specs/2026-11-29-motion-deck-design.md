# Motion deck for the defence: design (T-091)

Date: 29 November 2026. Status: draft for the maintainer's approval.

## Intent

The defence at the "Джон Атанасов" tournament is 15 minutes including questions: about 9 minutes of
talk and live demo, then questions. Presentation and defence are 20 of the 100 points. Today's deck
(`scripts/docs/build_pptx.py`, 14 slides, T-083) is accurate but static: bullet lists, cards and two
tables on a light background. The maintainer wants a complete redesign that makes the jury say
"wow", built on the project's existing design system and voice.

The wow comes from **the project's own data in motion**: a real fire spreading over the real Kresna
relief, 500 fires stacking into a probability map, the CPU and GPU agreeing cell by cell, the 2017
scar laid honestly over the result. The chrome stays as calm as the app (Apple's guidelines on the
web, Radix colours). Spectacle without truth would cost points in the Q&A, so every number on a slide
is a number of `docs/report/report.md`.

## Goals

- A Bulgarian HTML deck that the maintainer presents from his laptop, **fully offline**, as one file.
- Light and dark themes, switched with one key, chosen in the room after testing the projector.
- Motion that explains: each animation shows one idea of the outline (spread, ensemble, model,
  queue, equivalence, honest comparison).
- An interactive in-deck simulation as the fallback when the live app demo cannot run.
- The same file published as a private Claude Artifact.
- The editable `.pptx` stays in the submission package, rebuilt to the new storyline and look.
- A PDF of the deck (final state of each slide) for the package and the USB stick.

## Non-goals

- No change to `web/`, `api/`, `sim/` or any contract. The deck reads engine outputs; it does not
  change the engine.
- No new claims: no feature, machine, user or number that the report does not state.
- Not a replacement for the live demo of the real app.

## Anti-goals (failure even if it works)

- Motion for its own sake: a slide whose animation does not carry its message.
- Any wording that turns an estimate into a forecast ("прогноза", "предсказание", "тревога").
- Ember (orange) used for anything but fire; viridis used for anything but burn probability.
- A deck that needs the internet, a server or a build on the presentation day.
- Jank on the projector: dropped frames, layout shifts, a font swap, text too small to read at the
  back of the room.

## Constraints

- **Facts:** numbers come from `docs/report/report.md` (and its Bulgarian twin); a test fails if a
  number on a slide is not in the report (the pattern of `web/src/test/home.test.tsx`).
- **Terms:** "вероятност за изгаряне", "симулация на разпространението"; Kresna 2017 is "слабо
  съвпадение, не валидиране"; 0.11 and 0.23 are never called accuracy.
- **Design system:** `web/DESIGN.md` v3 and `web/src/tokens.css`: Radix sage/jade/orange/red/blue,
  the system font (Segoe UI Variable on the presentation laptop; full Cyrillic), ember only for
  fire, jade for the tint, viridis (`web/src/map/colorRamp.ts`) only for data, red only for errors,
  the 1-2-3 step sequence (outlined, ember ring, filled), squircle radii, materials, tabular numerals.
- **Accessibility:** probability is never shown by colour alone (legend with values, labels);
  `prefers-reduced-motion` shows each slide's final state; contrast at least the app's pairs.
- **Repository rules (CLAUDE.md):** branch `docs/T-091-motion-deck`, one PR, Conventional Commits,
  no AI attribution, SPDX header on every new source file, no large data files in git.
- **Time:** registration closed on 29 November; the defence is expected on 5 December. The deck is
  docs-only work, so the feature freeze of 1 December does not block it, but the finished deck must
  leave time for two rehearsals (M-12).

## Decisions taken in the conversation

| Question | Decision |
|----------|----------|
| Format | HTML deck for presenting; keep the `.pptx`, restyled; also a Claude Artifact copy |
| Live demo | Keep the real app demo; the deck holds an interactive simulation as the fallback |
| Theme | Both, switchable with one key |
| Storyline | Open to restructuring; the storyline below was approved |
| Build approach | A: one hand-built HTML file (below) |

## Approaches

- **A. One hand-built HTML file (chosen).** Plain HTML, CSS and JavaScript; Canvas 2D for rasters,
  WebGL for the lit terrain; data baked from the real engine by a script and inlined. One offline
  file, identical to the Artifact copy, in the app's visual language, no dependencies. Costs: the
  slide mechanics (navigation, speaker view, print) are written by hand.
- **B. Vite and React, reusing `web/` code**, bundled into one file. Reuses the colour ramp and the
  legend, but brings a toolchain into Codex's area and React weight that slides do not need.
- **C. A slide framework (Reveal.js or Slidev).** Navigation, speaker view and PDF for free, but its
  own visual language fights the design system, every animation is still custom, and Slidev needs a
  build step and Vue.

## The storyline (approved)

About 9 minutes, then questions. Slides advance in **builds**: the clicker's "next" first plays the
slide's next beat, then moves on, so the speaker sets the pace.

| # | Slide (working title) | What moves | Time |
|---|---|---|---|
| 0 | Opening: "Къде ще отиде огънят?" | The Kresna relief appears under a moving light; one ember lands at the demo ignition and a fire spreads with the wind; the title and the project name settle | 0:30 |
| 1 | The problem | The view moves to the 2017 scar; its outline draws itself; **2 175 ха** counts up; source line Sentinel-2 | 0:45 |
| 2 | One fire is not an answer | One simulated fire spreads; the same fire with other random numbers takes another shape; small multiples of real members fill the slide; they stack into the viridis probability map; "350 от 500 → 0,70" | 0:45 |
| 3 | The model | Zoom into a 3 × 3 block; the burning centre tries 8 neighbours; the formula assembles term by term; wind ramps 0 → 6 m/s and *p* moves 0,135 → ≈0,21; an uphill neighbour gains | 1:00 |
| 4 | Live demo | The 1-2-3 sequence (точка, вятър, карта) as the cue; the speaker switches to the app. Key **D** opens the in-deck simulation instead | 2:00 |
| 5 | Distributed system | A request travels browser → REST API → PostgreSQL queue → workers; two workers reach for one job and `SKIP LOCKED` gives it to one; a worker drops out, its lease runs out, the job returns | 1:00 |
| 6 | CPU first, then GPU | Two panels fill side by side, the GPU at the measured ratio; the difference map stays 0 (15 / 15, two GPUs); the planted 5 % error lights it in red (0,16–0,23); 9,8–13,4×; the Kresna fit: 1 512 runs, 241 s on the GPU against 2 172 s on the CPU | 1:00 |
| 7 | Kresna 2017, told honestly | The probability map of the primary run over the terrain; the scar outline over it; the gap between the assumed ignition and the scar is measured; Jaccard bars 0,00 / 0,11 / 0,23 with their meaning; "Слабо съвпадение, не валидиране" | 1:00 |
| 8 | Engineering | Test counts count up (90, 216, 97, 58); security measures; standards (REST/JSON, OpenAPI, GeoTIFF, CC BY 4.0); version control and review | 0:30 |
| 9 | Limits and what next | Limits said before the jury asks; next steps | 0:30 |
| 10 | Thanks | The opening fire burns out to a scar; QR code to the repository; "Благодаря. Въпроси?" | 0:15 |
| B1–B3 | Backup | Limits in detail; real versus simplified; the Kresna fit in detail | |

Slide 5's wording about machines follows report section 3 exactly (queue rules for workers on
several machines exist; the second GPU was used for the equivalence check). The builder checks every
claim of that slide against the report before writing it.

## Visual and motion language

- **Stage:** a 1920 × 1080 logical canvas, scaled to fit any screen with letterboxing in `--paper`.
  Content keeps a generous margin; one idea per slide; one large number or image as the hero.
- **Type:** the app's system font stack. Slide-scale sizes are new deck tokens in the same spirit
  as `tokens.css` (for example 120 px hero, 64 px title, 32 px body, 22 px caption) with
  `--tracking-title`; no text under 22 px at 1080 p.
- **Colour:** the app's semantic tokens in both themes through `light-dark()`. Burning cells ember;
  burned cells a neutral char (sage 11 or 12 at reduced opacity); probability viridis with the
  app's legend bar; the scar outline in ink with a hatch; the planted error in red.
- **Material and shape:** callouts and legends sit on the app's translucent material with its radii
  and shadows; the 1-2-3 steps reuse the app's step look.
- **Motion:** one thing moves at a time; enters ease out; durations at slide scale (about 400 to
  1200 ms for chrome, real-time or time-lapse for fire, never faster than the eye can follow);
  only transform, opacity and canvas drawing animate; 50 fps or more on the presentation laptop.
  Fire spreads by the engine's own arrival times, so the motion is the data. Reduced motion shows
  the final frame of every build.

## Architecture

```
scripts/docs/bake_deck_data.py   runs wildfire-sim on Kresna (CPU and CUDA), reads the scar and the
                                 fit results, writes compact data to dist-docs/deck-data/
docs/presentation/deck/          source: index.html, deck.css (deck tokens), deck.js (engine of the
                                 deck), slides/*.js (one module per slide), notes.bg.md (speaker notes)
scripts/docs/build_deck.py       inlines tokens.css, the source and the baked data into one file:
                                 dist-docs/deck.html; also dist-docs/deck.pdf (print, final states)
scripts/docs/build_pptx.py       rebuilt to the new storyline, with still frames exported from the deck
```

- **Data baked from the real engine:** the hillshade and elevation (from the Kresna `elevation.tif`),
  fuel, the arrival-time raster and probability of the demo run (row 247, column 262, 6 m/s toward
  225°, 500 members, seed of the report), a few single-member runs for slide 2 (ensemble size 1,
  different seeds), small multiples at reduced resolution, the primary Kresna 2017 run, the CPU and
  GPU outputs and their difference, and one run with the planted 5 % error if the benchmark tooling
  can produce it; otherwise slide 6 shows the reported numbers without a fabricated map.
- **Data is not committed:** `dist-docs/` is ignored. The deck is rebuilt from the engine and the
  Kresna rasters (`scripts/data` builds them from Copernicus); the build is documented in
  `docs/presentation/README.md`. The finished `deck.html` and `deck.pdf` go to the package folder and
  the USB stick, as the `.pptx` does today.
- **The in-deck simulation (key D):** a JavaScript copy of the model rules with the parameters of
  `config/spread_model.yaml`, running in a Web Worker on the Kresna grid; click to ignite, set the
  wind, run, read the map with the legend. It is labelled on screen as a copy of the model in the
  browser. The build checks it against the engine on fixed seeds: identical if the engine's
  counter-based random numbers are ported exactly, otherwise a stated statistical agreement.
- **Speaker view (key S):** a second window with the Bulgarian notes, the timer against the 9-minute
  budget, the current and next slide, kept in sync with the deck.
- **Controls:** next and previous by arrow keys, space, and PageUp/PageDown (presentation clickers);
  Home/End; number then Enter to jump; T theme; S speaker view; F fullscreen; B blank screen; R replay
  the slide; D the in-deck simulation; Esc closes overlays.
- **Artifact copy:** `deck.html` is published as a private Claude Artifact. Fullscreen and the
  speaker window may be limited inside the Artifact viewer; the local file is what is presented.

## Presentation setup and schedule (maintainer, 29 November)

- **Hardware:** this laptop (RTX 5050 Laptop GPU, Windows 11), with the projector as an extended
  display. The speaker view is built; performance is tuned and measured on this machine. The
  browser is the laptop's Chromium-based browser (Edge or Chrome), so `light-dark()`, WebGL and a
  second window from the deck can be relied on; the builder confirms the version.
- **Deadline:** the deck is finished by **2 December**, leaving three days for rehearsals.
- **If time runs short, drop in this order:** (1) the `.pptx` rebuild (the current `.pptx` stays in
  the package), (2) the speaker view, (3) the in-deck simulation. The HTML deck, its eleven slides and
  the PDF are not dropped.

## Calls made after the builder check

- **Which numbers may appear (builder's call, stated here).** Every number written as text on a
  slide or in the notes is a number of the report; the facts test checks it. Images are engine
  output for settings the report names, so they are data, not new claims: the demo run (row 247,
  column 262, seed 42, 6 m/s toward 225°), the report's Kresna equivalence case (6 m/s toward
  north-east, seeds 11, 22, 33) for the CPU/GPU difference map, and the primary Kresna 2017 run.
  Slide 7 says "около 1 км", as the report does, and draws no measured figure. Slide 2 labels no
  member with a value. Legend ticks, the timer and the D-key simulation are on an allowlist of the
  facts test. The in-deck simulation's agreement with the engine is a build check, not a slide claim.
- **Members on slide 2** are real members: a run of size 1 with seed 42 + k·0x9E3779B97F4A7C15
  reproduces member k of the seed-42 ensemble (`sim/include/wildfire/model.hpp`), so no engine change.
- **The planted 5 % error** needs an engine change, which is out of scope, so slide 6 shows the
  reported 0,16–0,23 as numbers, not as a map.
- **A CUDA engine for the bake:** the engine built in the main checkout has no CUDA. The bake builds
  one in this worktree (`sim/build-cuda/`, not committed) with the CUDA toolkit on this machine.
- **Tests run locally, not in CI.** The facts and banned-word tests are Python tests in
  `scripts/docs/`, run by hand and before each rebuild; CI (Codex's) is not changed. The offline
  Playwright walk is a pre-presentation check documented in `docs/presentation/README.md`.

## Verification

- A test reads `docs/report/report.md` and fails if a number on a slide or in the notes is not there.
- A test fails on banned words (прогноза, предсказание, тревога, валидиран used of the model).
- A Playwright script opens `deck.html` from disk with the network blocked, walks every build in both
  themes at 1920 × 1080 and 1280 × 720, saves screenshots, and fails on a console error or a request.
- Frame timing of each animation on the presentation laptop: 50 fps or more.
- The timing of the talk is checked in a rehearsal (M-12, T-086), not by the build.

## Left to the builder

- Final Bulgarian copy for each slide and the speaker notes, from `docs/presentation/outline.md`,
  `docs/report/bg/report.md` and `docs/presentation/qa.md`; `outline.md` is updated to the new order.
- Exact durations, easing curves and the deck type scale.
- How the terrain is lit (WebGL hillshade with a moving light, or a pre-rendered sequence) as long as
  it reaches 50 fps.
- The data encoding (PNG, base64 typed arrays) as long as `deck.html` stays under about 5 MB.
- The Linear issue (team WIL) and the brief `agents/tasks/active/T-091-motion-deck.md`, and the
  checkpoint at the end of the session.
