# C2: commission mode (Linear WIL-163)

Goal: a judge who opens the site lands on a pre-computed real scenario that plays at once, from
static files, with no API call; one action leads to "run your own". The scenario is data: a bundle
directory with a small manifest, swapped without code changes.

## Bundle format (`scenario.json`, format 1)

A directory, served as static files at `/scenario/` (the web app's `public/scenario/`):

| File | Content |
| --- | --- |
| `scenario.json` | The manifest below |
| `probability.png` | 8-bit grey: final burn probability, 0..255 for 0..1; a cell burned in any member is at least 1 |
| `arrival.png` | 24-bit RGB (red high byte): mean arrival step × 100 + 1, 0 = never burned. 24 bits hold runs up to 167,772 steps (ADR-0029 allows 28,800 in A2) |
| `height.png` | 16-bit as two 8-bit channels (red high, green low), elevation scaled to `elevation.min..max` |
| `fuel.png` | 8-bit grey: fuel class |
| `probability_<minutes>min.png` | One per horizon (ADR-0029 item 9), same encoding as `probability.png`; only when the run has horizons |

The grid is the run's grid reduced by an integer factor so that neither side exceeds 256 cells
(Кресна: 512 × 512 at 30 m becomes 256 × 256 at 60 m, the grid of the existing relief):
probability and horizons by block mean, arrival by the earliest arrival in the block, elevation by
block mean, fuel from the block's top-left cell (as `scripts/docs/bake_web_terrain.py` does).

`scenario.json` holds: `format` (`"wildfirebg-scenario"`), `format_version` (1), `placeholder`
(boolean), `place` and optional `note` in `en` and `bg`, `date` (ISO date of the event or null),
`landscape` (id, name, CRS, `bounds_utm`, `bounds_lonlat` as west, south, east, north, source grid
and cell size), `grid` (rows, cols, cell size, reduction factor), `elevation` (min, max), `run`
(engine version and commit, device, `model_version`, members, seed, `max_steps`, runtime, start,
ignition in the bundle grid, `wind` or `wind_series` exactly as the request held it), the time
fields copied from the run manifest (`time_step_s`, `time_basis`, `outside_calibrated_domain`; null
when the manifest has none, ADR-0029 item 11: an old manifest without `model_version` gets 12 s and
`approximate-grass-12s`), `layers` (file names, horizons with minutes), `burned_ha` (any member,
probability ≥ 0.5) and `files`: SHA-256 and size of every other file.

## Script: `scripts/docs/bake_scenario.py`

Python standard library only (so it runs in the repository-checks job without numpy): reads the
engine's GeoTIFF subset (ADR-0012) and writes PNGs with `zlib`.

- `--run <dir>`: an engine output directory (`run_manifest.json` and the rasters).
- `--api <url> --run-id <id>`: downloads `manifest`, `burn_probability.tif`, `arrival_time.tif` and
  each horizon file (`/v1/runs/{id}/outputs/<file>`) into a temporary directory, then bakes it.
- `--landscape <dir>`: the landscape directory (manifest, elevation, fuel); required for the relief
  and the bounds. The run's `landscape_sha256` must match its `manifest.json`.
- `--place-en`, `--place-bg`, `--date`, `--note-en`, `--note-bg`, `--placeholder`, `--out`,
  `--max-cells 256`. Prints the bundle size.
- Tests `scripts/docs/test_bake_scenario.py` (unittest, run in the repository-checks job): a tiny
  synthetic run (8 × 8 landscape and outputs written with the same GeoTIFF layout) gives a bundle
  whose PNGs decode to the expected values, whose checksums match, with block reduction, a horizon
  file, a wind series, an old manifest (12 s), a manifest without a valid `time_step_s` (null), a
  mismatched landscape refused, and the API download path against a local HTTP server.

## Web

- `src/api/scenario.ts`: the only fetches: `scenario.json` and the files, from
  `${BASE_URL}scenario/` (or `VITE_SCENARIO_URL`).
- `src/scenario/bundle.ts`: parse and check the manifest, verify each file's SHA-256 when
  `crypto.subtle` is there, decode the PNGs into the `Land` that the relief already draws.
- `src/scenario/time.ts`: the time as "≈ 1 h 20 min" from the bundle's own `time_step_s`, the step
  next to it, steps only when it is null. Its own text, so the map's time display is not touched.
- `src/scenario/ScenarioHero.tsx`: the home page's figure. It plays on arrival (not under reduced
  motion: it shows the final probability), says "Pre-computed scenario" (and "Placeholder" when the
  bundle says so), the place, date, wind, model version and members, the time, the area reached, the
  legend, and "Run your own simulation" (to `/map`). If the bundle cannot load it shows the current
  relief figure (`HomeRelief`).
- `src/three/Terrain.tsx` gains an optional `source` (a loader for the `Land`), so the relief draws
  the bundle instead of the baked demo run. Nothing else in the relief changes.
- Text: `src/i18n/locales/{en,bg}/scenario.json`, loaded with the home page. The hero's
  "Open the map" link becomes "Run your own simulation" (`home.open`).
- Shared files changed only additively: `Terrain.tsx` (one prop), the time-scale test (an
  allowance for `src/scenario/time.ts`), `playwright.config.ts` (port from `WILDFIRE_E2E_PORT`).

## Placeholder bundle

`web/public/scenario/`: the CPU engine on Кресна from the assumed 2017 ignition (row 247, column
262), 6 m/s toward 225°, 500 members, seed 42, 400 steps, today's provisional model. Marked
`placeholder: true` and says so in its note. Committed if under 2 MB.

## Serving

- Build time: the bundle is in `web/public/scenario/`, so Vite copies it to `dist/scenario/` and the
  container (`deploy/Dockerfile.web`) serves it from Caddy's `/srv/scenario/` with the other
  static files. Caddy already answers it without the API, and sends `no-cache`, so a swapped
  bundle is seen at once. To swap: run the script with `--out web/public/scenario` and rebuild.
- Second host: the same `web/dist` (scenario included) on any static host with an `index.html`
  fallback. The page and the bundle come from the same origin, so the CSP's `connect-src 'self'`
  holds. The API address is fixed at build time: `VITE_API_BASE_URL` set to the home server's
  public API (which then needs the second host in `WILDFIRE_CORS_ORIGINS` and in its CSP), or unset,
  in which case "run your own" opens the in-browser demo. Documented in `deploy/README.md`; nothing
  is deployed.

## Tests

- Vitest: manifest parsing (good, wrong format, missing file, bad time step), 24-bit arrival
  decoding, the time text in both languages with 12 s and 6 s steps and with none, the loader with a
  checksum mismatch, the hero (labels, placeholder, link, fallback).
- Playwright `e2e/scenario.e2e.ts`: with every `/v1` request aborted the home page plays the
  scenario (the time readout advances), names it in both languages, passes axe, and "Run your own"
  opens the map; the served files match the checksums in `scenario.json`.
