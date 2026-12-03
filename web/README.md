# web: map application

React 18, Vite, TypeScript, Leaflet, react-i18next (ADR-0005).
Owner: Claude Code. Codex owns the end-to-end test infrastructure.
See the [HTTP API contract](../docs/api.md) and the [design system](DESIGN.md).

## Pages

`/` is the home page, `/map` is the map app and `/cluster` is the cluster page. Three reading
pages (T-067) are `/guide` (how to use the map), `/how-it-works` (the model in plain words) and
`/method` (method and validation). `src/router.tsx` selects the page and `src/Root.tsx` loads it on
demand. A web server must serve `index.html` for direct visits to every page path (Caddy's
`try_files {path} /index.html` does). The home page text is in
`src/i18n/locales/*/home.json`. Its figures are in `src/home/content.ts` and are checked
against the [English report](../docs/report/report.md).

The cluster page (`src/cluster/`, text in `src/i18n/locales/*/cluster.json`, styles in
`src/cluster/cluster.css`) reads `GET /v1/workers` and `GET /v1/stats` every five seconds. It
pauses while the tab is hidden and asks at once when the tab returns. It shows the totals, one
card per machine with its median time per simulation, and how the total splits between the listed
machines and the rest. It does not rank machines by those medians: the API does not say how large
each machine's simulations were (T-094). A failed refresh
keeps the last data and says so; with no data it shows an error with a retry button. Without an
API (the in-app demo) it shows sample data from `src/cluster/demoData.ts`.

The reading pages live in `src/learn/`: one lazy frame (`Learn.tsx`: header, page links, skip link,
the way on) and one lazy chunk per page (`Guide.tsx`, `HowItWorks.tsx`, `Method.tsx`), each with its
own text file (`learn.json`, `guide.json`, `how.json`, `method.json`) and one stylesheet
(`learn.css`). Every number they show is in `src/learn/facts.ts` with the repository file it comes
from; `src/test/learn.test.tsx` reads those files and fails if a number is not there. They are
linked from the home page, the map's command menu ("Go to") and each other.

## Run

Use Node 20 or later. From the repository root:

```sh
cd web
npm ci
npm run dev
```

If PowerShell blocks `npm.ps1`, use `npm.cmd` for the npm commands.

Open the Vite URL printed in the terminal (usually <http://127.0.0.1:5173>).
Choose **Open the map**, click inside the selected landscape, set the wind speed
and the direction it blows toward, then select **Run simulation**. You can also
focus the map, pan with the arrow keys and press Enter or Space to select the
centre of the visible map.

Vite reads `VITE_API_BASE_URL` when it starts or builds the app:

| Value                       | Behaviour                                                                                                                                                                                                                           |
| --------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Unset or blank              | The standalone demo uses an in-memory mock. It shows one synthetic landscape, simulates the queued, running and succeeded states, and renders bundled probability and arrival-time GeoTIFFs. The rasters are fixed for all inputs.  |
| An absolute HTTP(S) API URL | The HTTP adapter submits real jobs. For a separate local API, put `VITE_API_BASE_URL=http://127.0.0.1:8000` in `web/.env.local` or export it before starting Vite. Set the API's `WILDFIRE_CORS_ORIGINS` to include the web origin. |
| `/`                         | The HTTP adapter uses the page's own origin. The Docker build uses `VITE_API_BASE_URL=/` and Caddy sends `/v1/*` to the API.                                                                                                        |

The [native launcher](../docs/runbook.md#run-the-demo-locally) sets the web API URL and
CORS origin for the local stack. The API adapter code is in `src/api/`.

The map frames the selected landscape. When no landscape is available it shows
an overview of Bulgaria. Numbers use `Intl` for the active locale.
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
or when a new run replaces the current one. The browser keeps the current run
and result in memory. The HTTP service stores runs and outputs in PostgreSQL.

## Checks

From `web/`, after `npm ci`:

```sh
npm run lint
npm run check:locales
npm run check:tokens
npm run typecheck
npm test -- --run
npm run build
```

`check:tokens` checks `src/styles.css` for raw colours, font sizes and token-sized
spacing or radii. The tokens live in `src/tokens.css`. The theme (system, light, dark)
is in `src/ui/theme.ts`.

Vitest and Testing Library cover payloads, mock lifecycle, backoff/abort, input
validation, status and translated errors. A TypeScript AST test rejects raw JSX
text, direct expression literals, and literal accessible labels in main components.
The real Leaflet map, the full run flow and the 360px layout are covered by the
Playwright end-to-end tests below.

## End-to-end tests

`e2e/flows.e2e.ts` drives Chromium in both English and Bulgarian. It covers:

1. Success: click the map, set the wind, run. The status reaches Succeeded, the
   overlay image loads and the legend appears.
2. Error: the API answers `ignition_outside_landscape`. The translated message is
   shown, and no overlay or legend is drawn.
3. Layout at 360 px: no horizontal page scroll, every control can be scrolled into
   view, and a run still works.
4. Simulation length in the request and client-side checks for clicks outside
   the landscape.

Playwright builds the app with `VITE_API_BASE_URL` set to the preview origin and
serves it with `vite preview` on port 4173. `e2e/mockApi.ts` intercepts the API
requests used by the tests, so these checks run without an API server, database
or engine. The probability and arrival-time fixtures are in
[`src/test/fixtures/`](src/test/fixtures/README.md). OpenStreetMap tiles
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

Start the stack from the [runbook](../docs/runbook.md#run-the-demo-locally).
Open the printed web URL and choose **Open the map**.

1. `GET /v1/health` (printed by `start`) reports `status: ok`.
2. Keep "Synthetic hills", click inside the tile the map shows, set 6 m/s, and
   select Run simulation. The status reaches Succeeded,
   and the overlay and legend appear.
3. Reload the map for a fresh run. Zoom out and click outside the tile.
   "Choose an ignition point inside the landscape." appears before submission.
4. In the browser's device toolbar, set the width to 360 px. The page does not
   scroll sideways, and every control can be reached.
5. Stop the stack with `./scripts/dev/demo.ps1 stop` on Windows or
   `bash scripts/dev/demo.sh stop` on Linux.

The [recorded demo](../docs/demo/README.md) contains earlier screenshots, run IDs
and timings.

Attribution footer text is copied through translation keys from
the [data attributions](../docs/data/ATTRIBUTION.md). `package-lock.json` pins
the resolved dependencies.

## Wind compass, wind arrow and current wind (T-035)

Under the speed and direction fields the sheet has a compass (a slider with `aria-valuetext`:
drag the needle, arrow keys turn it by 5 degrees, Page Up and Page Down by 45, Home sets north),
eight presets (a radio group) and the button "Use the current wind here". They write the same
two fields as before, in degrees clockwise from north, the direction the wind blows toward
(`docs/api.md`); the request is unchanged. The code is `src/map/WindControls.tsx` and
`WindCompass.tsx`, loaded on demand, with text in `src/i18n/locales/*/wind.json` and styles in
`src/map/wind.css`.

On the map an arrow at the ignition point shows the same direction (`src/map/windArrow.ts`). It
starts outside the ignition marker, takes no clicks and is hidden from screen readers: the compass
and the field notes give the direction in words.

The button asks the Open-Meteo forecast API for the current wind at the ignition point
(`src/map/currentWind.ts`, the only code that calls it; source D4, CC BY 4.0, the attribution is
shown beside the button). Open-Meteo gives the direction the wind comes from, so the app turns it
half a turn (`towardFromFrom`). The lookup is cancelled, and a late answer ignored, when a run starts or the ignition moves, and the button is off during a run. The attribution links "Open-Meteo.com" and "CC BY 4.0" separately, as the provider's terms ask. A speed above 30 m/s is clamped and the message says so; a
direction or speed outside the limits is rejected. On a network error, a bad answer or an
out-of-range value the message says so and both fields stay as they were. Nothing is stored. Tests:
`src/test/currentWind.test.ts` (mocked `fetch`), `src/test/wind.test.tsx` and `e2e/wind.e2e.ts`
(Open-Meteo answered with `page.route`).

## Probability overlay

geotiff.js (`geotiff` package, MIT licence, EOX IT Services GmbH) decodes the
single-band float32 raster returned by the API. The shared viridis-like ramp and
legend cover 0–100% with numeric quarter ticks; zero cells are fully transparent and shown as a separate
transparency swatch. The keyboard-accessible opacity control retains its value
between runs. Invalid probabilities, bad files and mismatched dimensions produce
a translated `engine_error` message and no layer.

The map frames the landscape using its `bounds` and places the result using
`grid.bounds`. If bounds are missing or invalid, `src/map/bounds.ts` estimates
them from the north-west `origin`, grid size and cell size. It uses 111,320 metres
per latitude degree and scales longitude by the cosine of the origin latitude.

When a result has a readable arrival-time raster, the time control reveals cells
using their mean ignition steps. It shows the simulation step and approximate
time together. The static probability overlay still works if that raster is
absent or unreadable. Decoder, colour, bounds and opacity tests use fixtures.

## Result line and recent runs

Under a result the app says when, where and how long the run took: "Computed on
2 Dec 2026, 12:15 on Homelab, GTX 1660 (graphics card) in 0.4 s". The time is
`finished_at`, shown in the browser time zone and the interface language, with
the exact UTC value in the `<time datetime>` attribute. The device comes from the
run `device` field (`cpu` or `cuda:<name>`), the worker from its public `worker`
name. A run without a device shows no device text. The duration is
`finished_at - started_at`; if either is missing, the wall time measured in the
browser is shown and labelled as such. The sentence links to `/cluster`.

The last five runs of the browser session are listed under the result, newest
first (time, landscape, wind, device, duration). They are kept in `sessionStorage`
(in memory if it is refused). Choosing one sets its landscape, ignition and wind
and redraws its overlay through the normal polling and result path, so no new run
is submitted. A result on screen is replaced as with a new run, so Undo brings it
back. The code is in `src/history/`; it loads with the first result, with its own
text (`history.json`) and stylesheet, and the map first-screen budget holds.
Tests: `src/test/run-history.test.tsx` and `e2e/run-history.e2e.ts`.
