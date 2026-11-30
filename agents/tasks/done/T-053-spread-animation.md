# T-053: Watch the fire grow: time slider, animation and burned area over time

- **Status:** Done. Merged as #154 on 29 November 2026, at the maintainer's instruction as an
  exception to the feature freeze; reviewed by Codex and by an independent Claude session
- **Owner:** agent:claude
- **Sprint:** 2
- **Depends on:** T-052 (the API route), T-057 and T-058 (same files; the tokens). T-060 decides the time label but does not block
- **Linear issue:** WIL-92
- **Related ADRs:** ADR-0021 (from T-051), and the ADR of T-060 if it is accepted
- **Branch:** `feat/T-053-spread-animation`

**What the maintainer asked for, 12 November 2026.** After testing the demo he asked for "a
timestamp of the simulation" and then explained it: "seeing how the fire grows, meaning from
moment one, let's say 10 minutes in, it would be at size X, and then at twenty minutes it would
be bigger, and thirty minutes it would be bigger", and whether after a long time it calms down
or keeps growing, depending on the wind and the other factors. This task is that feature. It was
already planned as the animation (decision M-16); it now also shows the size at each moment and
a growth chart, and it is no longer early in the cut order.

## Goal

After a run, the user can watch the fire grow and read how large it is at each moment: a time
slider and a play button show which cells have burned by then, a number gives the burned area so
far, and a small chart shows the whole growth curve. This is the strongest visual in the demo.
Hard gate: merged by 27 November.

## Scope

**In scope**

- `web/`: decode the arrival-time raster; the slider and the play and pause control; the
  animated overlay; the area readout; the growth chart; locale files; unit tests and Playwright
  flows. Only tokens of `web/DESIGN.md` (T-057).
- `web/e2e/mockApi.ts` and `web/src/api/mock.ts`: the mocked route and field (shared file rule in
  `agents/README.md`).
- `docs/demo.md`: a fourth scenario.

**Out of scope**

- `api/`, `sim/`. Exporting a video.
- Any conversion of steps to time outside the one function named below. Whether minutes may be
  shown at all is decided in T-060, not here.

## Acceptance criteria

- [ ] When the result has `arrival_time_url`, a time control appears: a slider from the start to the end of the run, a play and pause button, and the current moment as text. When the field is absent, the app behaves exactly as today.
- [ ] At slider position `t` the overlay shows only cells whose mean arrival step is at most `t`, coloured by burn probability with the existing colour ramp and legend. At the last step the picture equals the static overlay.
- [ ] **Size at each moment.** Next to the slider: the expected burned area so far, in hectares (the sum of burn probability times the cell area over the cells shown), and the area added in the last tenth of the run. Both change as the slider moves. At the last step the area equals the area of the static result.
- [ ] **Growth chart.** A small chart of burned area against time for the whole run, with a marker at the slider's moment. A run in which the fire dies out, or reaches the edge of the burnable land, shows a curve that flattens. The chart has a text alternative with the values at the start, the middle and the end.
- [ ] **One function formats the moment** (`formatMoment(step, maxSteps)`), and every place that shows a moment calls it. It returns the step ("step 120 of 400"). If the scale of T-060 is accepted, the same function adds approximate minutes with the "≈" sign, and nothing else changes. A test fails if another module turns steps into time.
- [ ] Playback runs at 30 frames per second or better on the 512 × 512 Kresna result on the maintainer's laptop, measured as in the T-041 checkpoint. It stops at the end and can be replayed.
- [ ] With `prefers-reduced-motion`, nothing plays by itself; the slider still works.
- [ ] Keyboard: the slider is reachable and operable with the arrow keys, play and pause with Space or Enter; the moment is announced through the existing `aria-live` region no more than once per second. The T-021 rules hold.
- [ ] Every string is an i18n key in English and Bulgarian. The label says that the picture is the typical arrival over many simulations, not a forecast of one fire.
- [ ] Unit tests cover the frame, the area and the chart data on a small fixture raster. A Playwright flow covers play, pause and the slider against the mocked API.
- [ ] The first-screen JavaScript budget in `web/DESIGN.md` still holds (`npm run check:budget`). CI is green.
- [ ] `docs/demo.md` gains a scenario that uses the animation.

## How to test

```
cd web
npm run lint && npm run check:locales && npm run check:tokens && npm run typecheck
npm test -- --run && npm run build && npm run check:budget
npm run test:e2e
```

Then on the local stack: one run on Kresna with Standard length, play it, drag the slider, and
compare the last area with the static result. One run with wind 0 on the synthetic tile, to see
a curve that flattens.

## Notes for the agent

- **Start by invoking the `frontend-design` skill**, before any code.
- **Rendering.** Decode both rasters once (the decoder in `web/src/map/decoder.ts` handles the
  ADR-0012 GeoTIFF subset). Precompute the RGBA image of the full overlay; a frame is that image
  with alpha zero where `arrival > t` or the cell holds the no-data value. Draw frames on a
  canvas and move only the threshold, so a frame costs one pass over 262,144 cells.
- **Area and chart from one pass.** Sort nothing per frame. Build once a table of the summed
  burn probability per arrival step (a histogram over steps, then a running sum). The area at
  `t` is one lookup times the cell area, and the chart is that table. The cell area comes from
  the landscape's resolution (30 m gives 0.09 ha).
- **Does the fire calm down?** In the model a cell burns for a few steps and then burns out, and
  a run stops when nothing is burning (`docs/model/spread-model.md`, "Step rule"). The burned
  area never shrinks, but the area added per interval can fall to zero. That is what the second
  number and the slope of the chart show. Do not draw a "currently burning" layer: the browser
  does not have the fuel raster that it would need.
- **Playback speed.** The slider spans up to 1000 steps. Play the whole range in about 8 to 12
  seconds whatever the length, rather than one step per frame.
- **Meaning.** The raster holds the *mean* arrival step over the members in which the cell
  burned. The label must say so in plain words (for example "typical arrival"), and must not
  suggest a forecast of a single fire.
- **Chart.** A plain SVG path. No chart library: the budget does not allow one and one line does
  not need one.
- **Motion rules.** Follow the motion tokens and the reduced-motion handling of `web/DESIGN.md`.
  Only the canvas content changes; do not animate layout.
- **Load on demand.** Fetch and decode the arrival raster only when the result has the field,
  and keep the code out of the first-screen bundle if the budget needs it.
- The exact field name and route come from T-052's checkpoint. Do not guess them.

## Done when

Definition of done holds, the criteria above are met, a short screen recording or a set of
frames is attached to the PR, and the checkpoint names T-059 as next.
