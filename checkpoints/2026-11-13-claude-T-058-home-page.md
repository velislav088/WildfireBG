# Checkpoint: 2026-11-13, claude, T-058 home page

- **Agent:** claude (web path)
- **Session length:** one session, after T-057
- **Sprint:** 1
- **Branch(es):** `feat/T-058-home-page`, stacked on `feat/T-057-design-system` (#131)
- **PR(s):** the pull request that carries this file, with #131 as its base until that merges.
  Reviewer: Codex. Not merged.

## Done this session

Started with the `frontend-design` skill (invoked once for the web path in this session; the
design system it works in is T-057).

- **Two pages.** `/` is the home page, `/map` is the map app. A 50-line router
  (`src/router.tsx`, history API, no dependency) and `src/Root.tsx`, which loads each page on
  demand. The home page never loads Leaflet, map tiles or the GeoTIFF decoder; a Playwright test
  checks the network.
- **Home page** (`src/home/Home.tsx`): a headline as a question, one sentence, one button, the
  disclaimer, and next to them a real result; then how it works (three steps), why a graphics
  card, how far to trust it, and four links. English and Bulgarian, light and dark.
- **A real result image.** I ran the CPU engine on the Kresna tile (500 members, seed 42, wind
  6 m/s toward 225°, ignition row 247, column 262), coloured the raster with the app's ramp and
  saved it as a 16 KiB PNG (`src/assets/home-result.png`). The ember dot is the ignition point.
- **Numbers.** Every number is in `src/home/content.ts`, and `src/test/home.test.tsx` reads
  `docs/report/report.md` and fails if one is missing or different.
- **Text in its own file.** `home.json` in both locales, loaded with the page, so the first screen
  of the map did not grow. `check:locales` now checks `common.json` and `home.json` (130 keys).
- **Budget per page.** `check-budget.mjs` now uses Vite's manifest and measures each page's first
  screen: map 118.1 KiB, home page 71.4 KiB (budget 120).
- **Shared pieces.** `LanguageSelect` was taken out of `App.tsx` so both pages use it.
- **Docs:** `web/DESIGN.md` (pages and the home page, measured budget), `web/README.md` (pages,
  run), root `README.md` quick start (home page first).
- **Screenshots:** `docs/demo/screenshots/home-v1/`, eight images, English and Bulgarian, light and
  dark, 1280 and 360 px.

## Decisions made or changed

- **Leaflet's stylesheet moved to `main.tsx`.** When the map became a lazy page, Leaflet's CSS
  arrived after ours and won on equal specificity: the zoom buttons shrank to 30 px (caught by the
  44 px target test). Importing it first, as before, restores the order. Cost: about 1.5 KiB of CSS on
  the home page.
- **"Run addresses that work today still open their run" is moot.** The app has no address per
  run (the run id is state, not a route), so there is nothing to keep. The map page is at `/map`.
- **The GTX 1660 speed-up is not on the page.** The report quotes only the RTX 5050 speed-up; the
  GTX 1660 numbers are in `docs/model/benchmarks.md` against a different CPU. The rule that every
  number is in the report decided it. T-015 may add them to the report first.
- **The page does not name the competition or the maintainer.** Nothing on it depends on the
  project's name except the locale key `app.title` (M-22).

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- `npm run lint`, `typecheck`, `check:locales`, `check:tokens`: clean.
- Vitest: 64 passed (59 before; five new: numbers against the report, text in both languages,
  links, route function, navigation without a reload).
- Playwright: 46 passed. New `home.e2e.ts`: axe in light and dark, English and Bulgarian, at 1280
  and 360 px (eight combinations); no horizontal scroll; the disclaimer is visible without
  scrolling; the home page requests no tiles and no map chunk; the link opens the map; Back returns;
  a direct link and a reload work on `/map`; the language survives the move. Existing tests now go
  to `/map` (a one-word change in each file, named for Codex), and two URL assertions in
  `sheet.e2e.ts` end in `/map`.
- Lighthouse 13 mobile, three runs each: home page 100, 100, 100; map 94, 94, 99; layout shift 0 on
  both.
- **Not done:** a direct link on the real local stack and behind Caddy. Vite's server answers
  `/map` with `index.html`, which the Playwright run exercises; Caddy is T-014's.

## Blockers and open questions

- **For Codex (T-014):** the Caddyfile needs `try_files {path} /index.html` so that `/map` works on a
  direct link and a reload. Also the smoke test (T-023) still finds the root element at `/`.
- `docs/runbook.md` says the demo opens the map at the printed address; it opens the home page now.
  Codex's file; one sentence.

## Proposals outside scope

- The command menu has no "Go to" group yet; T-059 adds it, with the home page as a target.
- A link from the map to the home page (the wordmark). Small; part of T-059's "Go to".

## Next three actions

1. [claude, api] [WIL-84 T-046] Queue rules for remote workers, on top of T-045.
2. [claude, api] [WIL-100 T-060] The approximate time scale ADR.
3. [codex] Review #131, this pull request and #127.

## Notes for the next session

- Both web branches are stacked: #131 (T-057), then this one. Merge in that order.
- The worktrees are `Projects\WildfireBG-t057` and `Projects\WildfireBG-t058`; the second has a
  symlinked `node_modules`. Remove both after the merges.
- Stop any `vite preview` before running Playwright: it reuses a server on port 4173.
