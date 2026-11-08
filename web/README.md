# web: map application

React 18, Vite, TypeScript, Leaflet, react-i18next (ADR-0005).
Owner: Codex. Contract: `docs/api.md`.

## Run

```sh
cd web
npm ci
npm run dev
```

Open http://127.0.0.1:5173. With `VITE_API_BASE_URL` unset, the app uses an in-memory
mock adapter. Click the map, set wind speed and the direction it blows toward,
then select Run simulation. The mocked run moves through queued, running and
succeeded, then decodes the bundled float32 GeoTIFF into a coloured probability
overlay. Demo mode uses canned fixture data; the real adapter follows in T-006.

For the HTTP service, set `VITE_API_BASE_URL=http://localhost:8000` before starting
Vite (or use web/.env.local). The T-002 service validates requests and queues jobs;
real engine execution requires T-006. All requests stay in src/api/.

The map starts at 42.7 N, 25.5 E, zoom 7. Numbers use Intl for the active locale.
All interface text, errors, Leaflet controls and attribution use react-i18next keys
under src/i18n/locales/en/. English is the only populated locale until T-012.
OpenStreetMap tile labels retain their source language. Internet access is needed
for base tiles; markers and probability layers are rendered locally.

Run polling starts immediately, backs off from 500ms to a 5-second maximum and
stops on succeeded, failed or expired. Fetch and timers are cancelled on unmount
or when a new run replaces the current one. Runs/results remain in memory only.

## Checks

```sh
npm run lint
npm run typecheck
npm test -- --run
npm run build
```

Vitest and Testing Library cover payloads, mock lifecycle, backoff/abort, input
validation, status and translated errors. A TypeScript AST test rejects raw JSX
text, direct expression literals, and literal accessible labels in main components.
Manual browser QA covers the real Leaflet map and 360px layout; no Playwright
tests are committed here (T-009 owns the end-to-end test).

Attribution footer text is copied through translation keys from
docs/data/ATTRIBUTION.md. Libraries: React (MIT), Leaflet (BSD-2-Clause), Vite,
TypeScript and react-i18next; package-lock.json pins resolved dependencies.

## Probability overlay (T-007)

geotiff.js (`geotiff` package, MIT licence, EOX IT Services GmbH) decodes the
single-band float32 raster returned by the API. The shared viridis-like ramp and
legend cover 0–100%; zero cells are fully transparent and shown as a separate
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
