# web: map application

React 18, Vite, TypeScript, Leaflet, react-i18next (ADR-0005).
Owner: Claude Code (since 9 November 2026; Codex owns the e2e infrastructure). Contract:
`docs/api.md`. Design system (Apple's Human Interface Guidelines, Radix Colors, the tokens, the layout and the
reasons for them): [`DESIGN.md`](DESIGN.md).

## Pages

`/` is the home page and `/map` is the map app (T-058). The router is `src/router.tsx`; each page
loads on demand (`src/Root.tsx`). A web server must answer `/map` with `index.html`. The home page's
text is `src/i18n/locales/*/home.json`, its numbers are `src/home/content.ts`, and a test checks each
number against `docs/report/report.md`.

## Run

```sh
cd web
npm ci
npm run dev
```

Open http://127.0.0.1:5173 (the home page; the map is at /map). With `VITE_API_BASE_URL` unset, the app uses an in-memory
mock adapter. Click the map (or focus it, pan with the arrow keys and press Enter/Space
to choose its centre), set wind speed and the direction it blows toward,
then select Run simulation. The mocked run moves through queued, running and
succeeded, then decodes the bundled float32 GeoTIFF into a coloured probability
overlay. Demo mode uses canned fixture data; the real adapter follows in T-006.

For the HTTP service, set `VITE_API_BASE_URL=http://localhost:8000` before starting
Vite (or use web/.env.local). A value that starts with `/` (for example `VITE_API_BASE_URL=/`) means
the site's own origin: one build then works on every address it is served from, which is what
the Docker image and any reverse proxy in front of it need. The T-002 service validates requests and queues jobs;
real engine execution requires T-006. All requests stay in src/api/.

The map starts at 42.7 N, 25.5 E, zoom 7. Numbers use Intl for the active locale.
All interface text, errors, Leaflet controls and attribution use react-i18next keys
under src/i18n/locales/en/ and src/i18n/locales/bg/. The language selector uses native
language names and remembers the choice in localStorage when available. Without a saved
choice, the first supported browser language is used (including bg-BG and en-US);
unsupported preferences fall back to English. Blocked storage never prevents use.
Switching languages preserves wind inputs, the ignition point, map position and results.
OpenStreetMap tile labels retain their source language. Internet access is needed
for base tiles; markers and probability layers are rendered locally.

Run polling starts immediately, backs off from 500ms to a 5-second maximum and
stops on succeeded, failed or expired. Fetch and timers are cancelled on unmount
or when a new run replaces the current one. Runs/results remain in memory only.

## Checks

```sh
npm run lint
npm run check:locales
npm run check:tokens
npm run typecheck
npm test -- --run
npm run build
```

`check:tokens` fails when `src/styles.css` holds a raw colour, font size, space or radius: those live
only in `src/tokens.css` (T-057). The theme (system, light, dark) is `src/ui/theme.ts`.

Vitest and Testing Library cover payloads, mock lifecycle, backoff/abort, input
validation, status and translated errors. A TypeScript AST test rejects raw JSX
text, direct expression literals, and literal accessible labels in main components.
The real Leaflet map, the full run flow and the 360px layout are covered by the
Playwright end-to-end tests below.

## End-to-end tests (T-009)

`e2e/flows.e2e.ts` drives Chromium through three flows in both English and Bulgarian:

1. Success: click the map, set the wind, run. The status reaches Succeeded, the
   overlay image loads and the legend appears.
2. Error: the API answers `ignition_outside_landscape`. The translated message is
   shown, and no overlay or legend is drawn.
3. Layout at 360 px: no horizontal page scroll, every control can be scrolled into
   view, and a run still works.

No API server, database or engine is needed. Playwright builds the app with
`VITE_API_BASE_URL` set to its own origin and serves it with `vite preview` on port 4173. `e2e/mockApi.ts` then answers every `/v1` request as `docs/api.md` describes,
using the same queued, running, succeeded lifecycle as the in-app mock. The overlay
is the T-007 fixture `src/test/fixtures/burn_probability.tif`. OpenStreetMap tiles
are replaced by a blank image. Selectors use roles and labels, and expected text
is read from the matching locale file. There are no fixed waits.
`e2e/accessibility.e2e.ts` adds keyboard-only simulation flows, visible focus, 44 px
touch targets and 360 px overflow checks in both languages. `@axe-core/playwright`
scans the initial, result and translated error states with no rule exclusions and
requires zero violations of any severity. It attaches full axe results to the test report.
Automated checks cannot establish full screen-reader compatibility; manual assistive-technology
assessment remains useful. Map instructions are visible and linked through `aria-describedby`;
run updates use a persistent polite live region and errors use alerts.

`e2e/language.e2e.ts` also checks switching with a completed result, persistence across
reload, regional browser preferences and blocked storage.

The locale check runs in CI and recursively compares leaf keys in both catalogues. It
rejects missing or extra keys, malformed JSON, empty/whitespace strings and non-string
values. Run it after editing either catalogue. Known landscape names are translated;
names of future unknown API landscapes and third-party proper names retain their source
spelling. Copernicus product names, authors, licence identifiers and URLs are preserved.

```sh
cd web
npm ci
npx playwright install chromium     # once per machine (CI adds --with-deps)
npm run test:e2e
npx playwright test --repeat-each=10   # flakiness check
npx playwright show-trace test-results/<test>/trace.zip   # after a failure
```

A failing test keeps a screenshot and a trace under `test-results/`. In CI the
"Web end-to-end (Playwright)" job uploads them as the `playwright-failures`
artifact.
Successful 360 px flows also save full-page screenshots for both languages in
`test-results/`; CI uploads them as `playwright-mobile-locales`.

## Manual smoke test against the local stack

Not part of CI. It checks the same flows against the real API, worker and CPU
engine. Start the stack as in `docs/runbook.md`, "Run the demo locally"
(`./scripts/dev/demo.ps1 start` on Windows, `bash scripts/dev/demo.sh start` on
Linux), then open the printed URL.

1. `GET /v1/health` (printed by `start`) reports `status: ok`.
2. Keep "Synthetic hills", click inside the tile the map shows, set 6 m/s, and
   select Run simulation. The status goes to Succeeded within about 15 seconds,
   and the overlay and legend appear.
3. Zoom out and click well outside the tile, then run. "Choose an ignition point
   inside the landscape." appears and no overlay is drawn.
4. In the browser's device toolbar, set the width to 360 px. The page does not
   scroll sideways, and every control can be reached.
5. Stop the stack with `./scripts/dev/demo.ps1 stop`.

`scripts/dev/demo_evidence.py` scripts these steps and records run ids and
screenshots (see `docs/demo/README.md`).

Attribution footer text is copied through translation keys from
docs/data/ATTRIBUTION.md. Libraries: React (MIT), Leaflet (BSD-2-Clause), Vite,
TypeScript and react-i18next; package-lock.json pins resolved dependencies.

## Probability overlay (T-007)

geotiff.js (`geotiff` package, MIT licence, EOX IT Services GmbH) decodes the
single-band float32 raster returned by the API. The shared viridis-like ramp and
legend cover 0–100% with numeric quarter ticks; zero cells are fully transparent and shown as a separate
transparency swatch. The keyboard-accessible opacity control retains its value
between runs. Invalid probabilities, bad files and mismatched dimensions produce
a translated `engine_error` message and no layer.

Placement follows the T-007 brief and maintainer confirmation: `grid.origin` is
the north-west outer corner, rows south and columns east. Bounds use 111,320 metres
per latitude degree and longitude scaled by the cosine of origin latitude. This
is the brief's local approximation, rather than exact reprojection of the source
CRS. The contracts remain unchanged. The landscape list has no extent; adding
`bounds` there is proposed in the checkpoint, with no client workaround.

The 16,758-byte fixture in src/test/fixtures/ is synthetic test data, not engine
output. Decoder, colour/alpha, bounds, failure and retained-opacity tests run
without the real engine. Real engine overlay verification belongs to T-006.
