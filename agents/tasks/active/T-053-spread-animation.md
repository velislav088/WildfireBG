# T-053: Time slider and spread animation in the web app

- **Status:** Blocked (by T-052; T-041 and T-048 are merged)
- **Owner:** agent:claude
- **Sprint:** 2
- **Depends on:** T-052, T-041, T-048
- **Linear issue:** WIL-92
- **Related ADRs:** ADR-0021 (from T-051)
- **Branch:** `feat/T-053-spread-animation`

## Goal

After a run, the user can watch the fire spread: a time slider and a play button show which
cells have burned by each step (decision M-16). This is the strongest visual in the demo. Date
gate: merged by 27 November, or cancelled.

## Scope

**In scope**

- `web/`: decode the arrival-time raster, a slider and a play/pause control, the animated
  overlay, i18n keys, unit tests and Playwright flows.
- `web/e2e/mockApi.ts` and `web/src/api/mock.ts`: the mocked route and field (shared file rule in
  `agents/README.md`).
- `docs/demo.md`: a fourth scenario.

**Out of scope**

- Any text that presents a step as minutes or hours. Exporting a video. `api/`, `sim/`.

## Acceptance criteria

- [ ] When the result has `arrival_time_url`, a time control appears: a slider from step 0 to the run's `max_steps`, a play/pause button and the current step as a number. When the field is absent, the app behaves exactly as today.
- [ ] At slider position `t` the overlay shows only cells whose mean arrival step is at most `t`, coloured by burn probability with the existing colour ramp and legend. At the last step the picture equals the static overlay.
- [ ] Playback runs at 30 frames per second or better on the 512 × 512 Kresna result on the maintainer's laptop, measured as in the T-041 checkpoint. It stops at the end and can be replayed.
- [ ] With `prefers-reduced-motion`, nothing plays by itself; the slider still works.
- [ ] Keyboard: the slider is reachable and operable with the arrow keys, play/pause with Space or Enter; the step is announced through the existing `aria-live` region no more than once per second. The T-021 rules hold.
- [ ] Every string is an i18n key in English and Bulgarian. No string converts steps to time.
- [ ] Unit tests cover the frame computation (a small fixture raster). A Playwright flow covers play, pause and the slider against the mocked API.
- [ ] The first-screen JavaScript budget in `web/DESIGN.md` still holds (`npm run check:budget`). CI is green.
- [ ] `docs/demo.md` gains a scenario that uses the animation.

## How to test

```
cd web
npm run lint && npm run check:locales && npm run typecheck && npm test -- --run && npm run build
npm run check:budget
npm run test:e2e
```

## Notes for the agent

- **Rendering.** Decode both rasters once (the decoder in `web/src/map/decoder.ts` handles the
  ADR-0012 GeoTIFF subset). Precompute the RGBA image of the full overlay; a frame is that image
  with alpha zero where `arrival > t` or the cell holds the no-data value. Draw frames on a
  canvas and move only the threshold, so a frame costs one pass over 262,144 cells.
- **Playback speed.** The slider spans up to 1000 steps. Play the whole range in about 8 to 12
  seconds whatever the length, rather than one step per frame.
- **Meaning.** The raster holds the *mean* arrival step over the members in which the cell
  burned. The label must say so in plain words (for example "typical arrival"), and must not
  suggest a forecast of a single fire.
- **Motion rules.** Follow the motion tokens and the reduced-motion handling of `web/DESIGN.md`
  (T-041). Only the canvas content changes; do not animate layout.
- **Load on demand.** Fetch and decode the arrival raster only when the result has the field,
  and keep the code out of the first-screen bundle if the budget needs it.
- The exact field name and route come from T-052's checkpoint. Do not guess them.

## Done when

Definition of done holds, the criteria above are met, and a short screen recording or a set of
frames is attached to the PR.
