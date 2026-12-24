---
name: verify-wildfirebg
description: Launch the real WildfireBG stack (PostgreSQL, API, worker, CPU engine, Vite web app) from this checkout on Windows, drive the web app in a browser the way a user does, and keep evidence. Use it to prove a change to web/, api/, sim/ or config/ works end to end, not only in unit tests or the mocked Playwright suite.
---

# Verify WildfireBG in the real app

The surface is the web app: a Leaflet map where the user picks an ignition point, sets
wind and simulated time, runs a simulation and reads the burn-probability overlay. Behind
it run the FastAPI API, a job worker, the C++ engine (CPU) and a private PostgreSQL 16.
The API (`docs/api.md`) is a secondary surface; drive it with plain HTTP.

`npm run test:e2e` in `web/` is **not** this. It answers every `/v1` request from
`web/e2e/mockApi.ts`. Use this skill when the proof needs the real API, worker and engine.

The Docker Compose stack (`deploy/docker-compose.yml`, port 8180) is the hosting path.
Docker Desktop is usually not running on the laptop, so this skill uses the native
launcher `scripts/dev/demo.ps1` (`scripts/dev/local_stack.py`).

All commands run from the repository root of the checkout you are verifying, in Git Bash.

## Launch

### Once per checkout (a fresh worktree has none of these)

```sh
py -3.12 -m venv api/.venv
api/.venv/Scripts/python.exe -m pip install -e "api[dev]" cmake
(cd web && npm.cmd ci)
api/.venv/Scripts/cmake.exe -S sim -B sim/build -A x64 -DWILDFIRE_ENABLE_CUDA=OFF \
  -DWILDFIRE_BUILD_TESTS=OFF '-DCMAKE_POLICY_VERSION_MINIMUM=3.5'
api/.venv/Scripts/cmake.exe --build sim/build --config Release --parallel
```

About 2 minutes in all. Build warning MSB8029 (output under a Temp folder) is harmless.
Rebuild the engine whenever `sim/` changed. The doctor prints the commit the binary was
built at.

Create `.env` at the root (ignored by git). Copy `PG_BIN` from the main checkout's
`.env` (PostgreSQL **16** binaries folder). Pick three free ports. The main checkout's
demo uses the defaults 8000, 5173 and 5433, so worktrees use others:

```dotenv
PG_BIN=<folder with pg_ctl.exe, from the main checkout's .env>
WILDFIRE_API_PORT=8010
WILDFIRE_WEB_PORT=5183
WILDFIRE_DEMO_DB_PORT=5443
```

### Start

```sh
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts/dev/demo.ps1 start
```

From an empty `runs/local-demo/` it generates the seed-7 512×512 `synthetic-01`
landscape, runs `initdb`, starts PostgreSQL, applies migrations, then starts the API,
worker and Vite. It takes about 15 s. Ready is exit code 0 and these lines:

```
Demo ready: http://127.0.0.1:5183
Health: http://127.0.0.1:8010/v1/health
Engine: 0.3.0
```

That is the engine's version. The model's is separate: `config/spread_model.yaml` is 0.4-calibrated, and
`run.json` shows it as `time_basis: calibrated-0.4`.

Ready to drive means the doctor below passes. On failure the launcher prints the end of
the failing log and removes its runtime data. Logs are in `runs/local-demo/logs/`.

### Isolation

- Each checkout has its own instance in `runs/local-demo/` (owner marker and recorded
  PIDs). Two checkouts can run side by side with different ports.
- The launcher refuses a second `start` in the same checkout. Run `status` or `stop`.
- Drive only the instance whose `runs/local-demo/state.json` is in **your** checkout.
  Never drive or stop the maintainer's demo in another folder, or the hosted site.

## Doctor

Run it first, and whenever anything looks off. It is read-only.

```sh
node .claude/skills/verify-wildfirebg/scripts/doctor.mjs
```

It checks the state file, then runs the launcher's own `status` check: every recorded
process is alive and is the same process (PID and creation time), so a port or PID reused
by another checkout after `stop -KeepData` does not pass. Then `/v1/health` (`status` and
`database` ok), that the API's engine version matches the built binary, that
`synthetic-01` is served, and that the web app answers. Exit 0 means it is worth driving.

## Drive

The harness is Playwright from `web/node_modules` (Chromium is already installed for
it). Scripts load it with `createRequire(<repo>/web/package.json)`, because the
repository root has no `node_modules`.

The proven journey is one simulation from the map:

```sh
node .claude/skills/verify-wildfirebg/scripts/drive-run.mjs                      # English
node .claude/skills/verify-wildfirebg/scripts/drive-run.mjs --locale bg --speed 10 --toward 45 --hours 1
```

It reads the URLs from `runs/local-demo/state.json`, opens `/map`, waits for the
landscape `synthetic-01`, sets wind and hours, clicks the map (it tries points around the
centre until the API accepts one), presses **Run simulation**, and waits for
**Succeeded**, the overlay, the legend and the run id. Then it checks the side effects.
Add `--headed` to watch it.

Use at most `--hours 1` here. A step is 6 s on this landscape, so 2 hours are 1,200 steps, and the API
answers 503 to a run over 1,000 steps unless a GPU worker is online; this stack has only a CPU one.

The home page and the reading pages have their own script (about 30 s, because it plays the home
replay to its end):

```sh
node .claude/skills/verify-wildfirebg/scripts/drive-pages.mjs              # English
node .claude/skills/verify-wildfirebg/scripts/drive-pages.mjs --locale bg  # Bulgarian
```

For other journeys, write a script in the same style and keep these handles:

- Labels come from the locale files (`web/src/i18n/locales/<en|bg>/*.json`). Never
  hard-code the English text. Load the JSON and use `controls.landscape`,
  `controls.speed`, `controls.direction`, `controls.hours`, `controls.minutes`,
  `controls.run`, `map.label` (role `application`), `status.succeeded`,
  `overlay.legend` (role `img`), `overlay.opacity` (slider), `language.label` (select).
- `.probability-image` is the overlay canvas, and `.landscape-extent` is the tile outline.
- Routes: `/`, `/map`, `/cluster`, `/guide`, `/how-it-works`, `/method`, `/kresna`.
- Read the run id from the `POST /v1/runs` response (`page.waitForResponse`), not from
  the page. The page shows it **without** the `run_` prefix.
- The existing mocked specs in `web/e2e/*.e2e.ts` show the selectors for each feature.

The feature map is in [`features/README.md`](features/README.md). A proof covers every
entry point the map lists for the feature it claims.

## Evidence

Each run writes to `runs/verify-evidence/<timestamp>-<journey>/`. `runs/` is ignored by
git, and `demo.ps1 stop` removes only `runs/local-demo/`, so evidence survives cleanup.
`drive-run.mjs` writes:

- `01-map.png`, `02-submitted.png`, `03-result.png`, `04-step-1.png` (or `failure.png`):
  the action, the result, and the time slider at its first step.
- `summary.json`: the steps, every API request with its status, browser console errors,
  and `ok`.
- `run.json`: `GET /v1/runs/{id}` (state, request, device, durations). The stored
  request must equal what the form was given (landscape, wind speed and direction,
  `horizon_min`), or the run fails.
- `burn_probability.tif`: fetched from the API and checked as a real TIFF.
  Run outputs live in PostgreSQL (ADR-0019). The `runs/local-demo/outputs/<id>/`
  folder holds only the engine log and request.

Proof standards:

- Drive the real user path (map click, form fields, the Run button). Do not call
  internal setters, and do not `POST /v1/runs` yourself to prove a web change.
- Capture the action and the resulting state, not only the last screen.
- Check side effects next to what is visible: the API record, the stored raster, and
  the request the page actually sent (`summary.json` requests, `run.json` request).
- No mocks. Two external services are reached: the OpenStreetMap tile server for base
  tiles, and `api.open-meteo.com` when the user presses "Use the current wind here".
  Simulations need neither; `drive-run.mjs` types the wind instead.
- A worktree is deleted with its evidence. Copy the folder out before you remove the
  worktree, and name its path in the PR or checkpoint.

## Cleanup

```sh
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts/dev/demo.ps1 stop
```

It stops only the processes it recorded (checked by PID and creation time) and removes
`runs/local-demo/`. `stop -KeepData` keeps the database for a later `start`, and `reset`
also removes data kept earlier. Never kill `python`, `node` or `postgres` by name: the
maintainer may have a demo, a remote worker or the CI runner open. After a failed
attempt, run `stop` before you try again, so no ports or processes are left behind.
Evidence in `runs/verify-evidence/` stays.

## Helpers

| Script | What it does |
| --- | --- |
| `scripts/doctor.mjs` | Read-only health of this checkout's instance. Exit 0 if every check passes. |
| `scripts/drive-run.mjs` | One simulation from the map, in `en` or `bg`, with evidence. Exit 0 on proof. |
| `scripts/drive-pages.mjs` | Home, how it works, method and Kresna at 360 px, in `en` or `bg`: the live model's demo, the 0.3 labels, no sideways scroll. Exit 0 on proof. |

All are run with `node <path>` from the repository root, as shown above.

## Windows traps

- In Node scripts set `process.exitCode`. Do not call `process.exit()` while fetch
  sockets are open, because Node on Windows aborts with a libuv assertion (exit 127).
- Call `npm.cmd`, and run `.cmd` files as `.\file.cmd`. The agent session sets
  `NoDefaultCurrentDirectoryInExePath=1`.
- Windows Python does not understand `/c/...` paths. Use `cygpath -m` or relative paths.
