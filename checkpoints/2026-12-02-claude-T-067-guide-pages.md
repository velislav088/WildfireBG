# Checkpoint: 2026-12-02, claude, T-067 guide pages

- **Agent:** claude
- **Session length:** about 3 hours over 2 and 3 December (interrupted by a usage limit)
- **Sprint:** 1
- **Branch(es):** `feat/T-067-guide-pages`
- **PR(s):** see the PR for WIL-113

## Done this session

- T-067 (WIL-113): three reading pages in English and Bulgarian, linked from the home page ("Read more"), the map's command menu ("Go to") and each other (page links in the header, previous and next at the foot, a skip link).
  - `/guide`: what the app is not (not a forecast, not an official tool, not validated, a simple model), then seven numbered steps with a small SVG drawing each (landscape, ignition, wind and the compass, run, the probability map and legend, the time slider, recent runs), what each number means, and extras (command menu, undo, language and theme, the cluster page).
  - `/how-it-works`: the grid and the fuel classes, one step and its four factors with the worked grass example, many fires and Monte Carlo with a toy ensemble computed in the browser (labelled as an illustration), repeatable random numbers, why a graphics card (one benchmark as bars), why a CPU reference, and the parts of the system from click to map (browser, API, queue, workers, result).
  - `/method`: the CPU-GPU equivalence table, the speed table and the web-app times, the Kresna 2017 comparison (observed area, planned runs, Jaccard bars 0.00, 0.11 and the fitted 0.23, the verdict), the step length check, the test definitions of 2 December (76, 155, 152, 58, 27, 131; 599), and the known limitations. A source path under each part links the file on GitHub.
- Every number is in `web/src/learn/facts.ts`; `web/src/test/learn.test.tsx` reads `docs/report/report.md`, `docs/model/benchmarks.md`, `docs/model/validation.md`, `docs/model/plausibility.md`, `docs/submission/readiness.md`, `web/DESIGN.md`, `web/src/App.tsx` and the common locale, and fails if a number is not there.
- One lazy frame (`Learn-*.js`) and one lazy chunk per page; text in `learn.json`, `guide.json`, `how.json`, `method.json`; styles in `learn.css`. Added to `check-locales.mjs`, `check-tokens.mjs` and `check-budget.mjs` (three new first screens).
- Bulgarian text re-read after the Codex review: calques and unclear phrases rewritten (the GPU paragraph, "the cell behind the wind" now "от наветрената страна", "good to a factor of two"), terms kept consistent (симулация, симулирани пожари, вероятност за изгаряне).
- Failover: the page says only that a switched-off machine shows as offline, the others serve the queue, and the time this takes is measured separately.

## Decisions made or changed

- none. The test table quotes the report's dated table (2 December), not `docs/testing.md`, which changes with every new test; the page links both.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- `npm run typecheck`, `npx eslint .`, `npx prettier --check`, `npm run check:locales` (414 keys), `npm run check:tokens`: clean.
- `npx vitest run`: 213 passed (11 in `learn.test.tsx`). After the Codex review (3 December) the number guard is bound to the rendered values: every value in `facts.ts` is checked in its source file, every value a page shows is checked in the rendered text in English and Bulgarian, and no locale string of the pages may hold a digit of its own (product names excepted). Mutation-checked: seeds 3 to 4, planned runs 11 to 12, threshold 0.5 to 0.9, a typed 0.9 in the en and bg captions, a typed year in bg, the speed-up, the member count, the test total and a wrong value passed by the guide all fail the test.
- `npx playwright test` on a private port: 119 passed, 11 new in `e2e/learn.e2e.ts` (phone 360 px in en and bg, light and dark, each page with fit, 44 px targets and axe; heading order, landmarks and axe at 1280 px; the skip link; navigation from home and between the pages without a reload; the command menu for each page; no reading-page chunk on the home and map pages). The two `sheet.e2e.ts` tests fail only because they hard-code port 4173.
- `npm run check:budget` now builds and measures the deployment build (`VITE_API_BASE_URL=/`, as `deploy/Dockerfile.web`), and CI runs it in the Web job. Map, deployment build: 125.039 KiB on main, 125.253 with this PR; default build: 124.510 on main, 124.754 with this PR. Home 73.501, cluster 73.229, guide 79.208, how 80.023, method 80.360 (deployment build). Entry script 67,514 to 67,702 bytes gzip (+0.18 KiB, default build).
- Budget: raised from 125 to 126 KiB on 3 December 2026 by the manager, because the deployed build measured 125.0 on main before this PR (the earlier 125 limit was measured on the default build); the maintainer will be told. The PR's own entry growth (three route names, the lazy import and three command labels in two languages) had nothing cheap left to cut; a larger saving would be to load the demo-mode API adapter on demand (not measured; proposed below).
- `python scripts/docs/testing_evidence.py`: web 163, end-to-end 64, axe 12.
- Screenshots looked at in en and bg, light and dark, 1280 and 360 px; a set is in `docs/demo/screenshots/learn-v1/`. Fixed after looking: the neighbour drawing was off-centre, the toy ensemble spread too far, the fuel swatches were invisible in dark, rule lengths differed between sections, two source lines were merged into one.

## Blockers and open questions

- The map has 0.75 KiB of budget left on the deployment build (limit 126).
- The report's test table (152 web, 58 browser) is now behind `docs/testing.md` (160, 64) by this PR's tests; the page shows the dated table, so it stays true.

## Proposals outside scope

- The entry holds both API adapters (`HttpApi` and `MockApi`); loading the mock on demand would make every page smaller (not measured). It changes `src/main.tsx` and `src/api/create.ts`.

- The home page's "How it works" and "How far to trust it" sections could link to the new pages in place, not only in "Read more".

## Next three actions

1. [claude] [WIL-113 T-067] review by Codex, merge under the rule, deploy, look at the pages on the public address.
2. [claude] update the report's test table on the next docs pass if the jury copy should match `docs/testing.md`.
3. [maintainer] read the Bulgarian text of the three pages once.
