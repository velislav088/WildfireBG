# WIL-185: 3D relief for any landscape

- **Status:** Blocked: the relief data of a landscape has no route yet (see Notes)
- **Owner:** agent:claude
- **Depends on:** the on-demand landscapes of ADR-0030 (WIL-178 and the issues after it)
- **Linear issue:** WIL-185
- **Related ADRs:** ADR-0030; a new ADR for the elevation route
- **Branch:** `feat/WIL-185-relief-any-landscape`

## Goal

The relief that today exists only for the Kresna tile opens for every landscape the app can run on,
including one that was just built on demand.

## Scope

**In scope**

- `web/src/three/`, the relief on the map page (`MapRelief.tsx`, `RELIEF_LANDSCAPES`), its texts and
  tests, and the route that serves a landscape's elevation once its ADR is accepted.

**Out of scope**

- The time-lapse with contours and the uncertainty band. The two baked runs, `terrain/kresna` (model
  0.3, for `/kresna`) and `terrain/kresna-demo` (model 0.4, for the home page).

## Acceptance criteria

- [ ] The scene opens for a newly built landscape in under 3 s on the laptop: the median of 5 runs,
  with the times written down.
- [ ] The map page requests no 3D code before the 3D view is opened (an e2e check).
- [ ] The home page requests 3D code only after its first screen is ready. With the browser's data saver
  on, it shows the still picture and a "Show in 3D" button, and requests 3D code only after a click
  (an e2e check for each).
- [ ] Without WebGL, or on a weak device, the flat view still opens.
- [ ] Codex has reviewed it.

## How to test

`npx vitest run` and `npm run test:e2e` in `web/`, `npm run check:budget`, then the real-app check in
`.claude/skills/verify-wildfirebg/SKILL.md`.

## Notes for the agent

- **The API serves no elevation** (`docs/api.md`), and ADR-0030 leaves the relief out of its scope.
  The relief reads files baked by hand. So the first step is a short ADR: which route, which format
  and size, and who reduces the grid. It is a contract change, so the maintainer accepts it first.
- `loadLand(name)` in `web/src/three/land.ts` is the one place that fetches a relief, and `Terrain`
  takes the bake's name in its `land` prop. A new source goes behind `loadLand`.
- The maintainer decided on 24 December that the home page keeps loading its relief by itself when the
  browser is idle. It is the one exception. The page does not read the data-saver setting yet.
- Today the map page opens Kresna in 3D by itself where WebGL works (`reliefOn` in `App.tsx`), so choosing
  Kresna loads three.js. The rule above means that it starts flat; confirm this with the maintainer.
- The saved plan of 11 December (`2026-12-11-C1-3d-time-lapse.md`, outside the repository) is about the
  time-lapse. What still holds for this task: rendering on demand, the device tiers, the
  adaptive resolution and the performance budget. Out of date: its Kresna run is 400 steps of 12 s, and
  it assumes a relief from `public/terrain/<landscape>/`.

## Done when

`agents/shared/definition-of-done.md` holds and the acceptance criteria are met.
