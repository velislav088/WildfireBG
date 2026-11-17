# api: job API

Python 3.12, FastAPI, Pydantic v2, PostgreSQL 16 queue (ADR-0009).
Owner: Codex. Contract: `docs/api.md`.

Implements the v1 routes, strict validation, spatial ignition lookup, server seeds,
PostgreSQL queue, leases, rate limiting and output serving. Unit tests inject a
test-only `FakeEngine`; production uses `SubprocessEngine` to invoke the real CPU
CLI. `/v1/health` discovers the binary's version and returns 503 when the binary
or database cannot be reached.

## Setup and run

From the repository root, create a virtual environment and install the package:

```sh
python -m venv api/.venv
# Activate api/.venv for your shell, then:
pip install -e 'api[dev]'
```

Use PostgreSQL 16. Copy `api/.env.example` values into your shell's environment
(the API does not load `.env` automatically). All relative paths resolve from the
working directory. Run the following from the repository root:

```sh
python -m wildfirebg_api.queue  # applies repeatable schema migrations (0001 to 0005)
uvicorn wildfirebg_api.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers
# Separate terminal, same environment:
python -m wildfirebg_api.worker
```

The worker invokes the real engine. `/docs` exposes OpenAPI. An unreachable binary
fails runs with `engine_error`; production never silently produces fake output.

## Environment

| Variable | Default / purpose |
| --- | --- |
| `WILDFIRE_DATABASE_URL` | PostgreSQL connection string from `.env.example` |
| `WILDFIRE_ENV` | `production`; only `development` accepts client seeds |
| `WILDFIRE_LANDSCAPES_DIR` | `./data/landscapes`; one child directory per landscape |
| `WILDFIRE_EXTRA_LANDSCAPES_DIRS` | empty; more landscape roots, separated by `;` on Windows and `:` elsewhere. The first root with a given id wins. A directory without both `fuel.tif` and `elevation.tif` is skipped |
| `WILDFIRE_RUNS_DIR` | `./runs`; worker scratch space for engine attempts, not a user-supplied path. The API process does not read it |
| `WILDFIRE_MAX_OUTPUT_BYTES` | `16777216`; largest single output file a worker stores. A larger file fails the run with `engine_error` |
| `WILDFIRE_OUTPUT_RETENTION_HOURS` | `168`; a succeeded run older than this becomes `expired` and its outputs are deleted |
| `WILDFIRE_LEASE_SECONDS` | `45`; how long a claim lasts. The worker renews it every third of this while the engine runs, so a run may take longer than the lease |
| `WILDFIRE_MAX_ATTEMPTS` | `3`; claims after which an abandoned run fails with `engine_error` instead of going back to the queue |
| `WILDFIRE_WORKER_NAME` | the host name; stored in `runs.worker` on each claim and written in the `run_finished` log line. It is in no API response |
| `WILDFIRE_WORKER_PUBLIC_NAME` | empty; disables public registration. Otherwise an explicit unique public label, 1–48 ASCII letters, digits, spaces or hyphens, starting with a letter (ADR-0025) |
| `WILDFIRE_WORKER_CLAIM_DELAY_S` | `0`; a worker claims only runs queued for at least this long. A CPU worker uses a few seconds so that a GPU worker, with `0`, is first |
| `WILDFIRE_LANDSCAPE_REFRESH_S` | `600`; how often a worker re-reads which landscapes it can serve |
| `WILDFIRE_KEEP_RUN_FILES` | unset; `1` keeps each attempt directory on the worker disk for debugging |
| `WILDFIRE_ENGINE_BIN` | `./sim/build/wildfire-sim`; real CLI executable (use `.exe` on Windows) |
| `WILDFIRE_ENGINE_CONFIG` | `./config/spread_model.yaml`; passed through to CLI |
| `WILDFIRE_ENGINE_TIMEOUT_S` | `120`; positive finite deadline; child is killed and waited for on timeout |
| `WILDFIRE_MAX_GRID_CELLS` | `512`; maximum rows and columns, as in the root example |
| `WILDFIRE_MAX_ENSEMBLE` | `2000`; operator may reduce the HTTP contract cap |
| `WILDFIRE_RATE_LIMIT_PER_HOUR` | `30` successful submissions per client address |
| `WILDFIRE_MAX_REQUEST_BODY_BYTES` | `65536`; positive maximum received HTTP body bytes |
| `WILDFIRE_TRUSTED_PROXIES` | empty; comma-separated IP addresses/CIDRs for trusted proxies only |
| `WILDFIRE_CORS_ORIGINS` | `http://localhost:5173`; comma-separated origins |

Each landscape directory has `manifest.json`, `fuel.tif` and `elevation.tif` as
specified in `docs/engine-interface.md`. The API uses manifest dimensions, name
and cell size, validates manifest CRS/dimensions against the fuel raster, and uses
that CRS and the fuel raster's affine transform to map WGS84 clicks to
cells. Fuel code 0 and nodata cells are not burnable. It does not read model
coefficients or change model parameters.
Result `grid.origin` uses the north-west outer corner, matching T-007's explicit
assumption while the contract's corner wording remains unspecified.

Submissions use a transaction-scoped per-client lock for atomic rate checks.
The rolling one-hour window is shared by API processes through PostgreSQL.
Exhaustion returns `429 rate_limited` with a conservative `Retry-After: 3600`
(seconds), also exposed to browsers through CORS. Invalid or over-cap requests
never create a queue row or invoke the engine. Member count is at most 2000
(operators may reduce it), each grid dimension at most 512 by default, and
duration at most 1000 steps. The duration cap remains the existing v1 schema cap.
The 30/hour, 2000-member and 512-cell defaults are provisional until M-04 is
decided; that decision may change the configured numbers.

Received bodies above the byte cap return `422 limit_exceeded` in the existing
error envelope before JSON parsing or queueing, including chunked bodies and
missing or misleading Content-Length headers. A body exactly at the cap is
accepted if valid. CORS returns allow-origin only for configured exact origins;
configure the public web origin without a wildcard. Body-limit errors include
the same CORS headers so the web app can translate the stable error code.

Behind Caddy, bind the API to a private/loopback listener, start uvicorn with
`--no-proxy-headers`, and set `WILDFIRE_TRUSTED_PROXIES` to Caddy's actual
socket IP/CIDR (for local Caddy, for example `127.0.0.1,::1`). Do not trust
all addresses or a network containing public clients. The API ignores
X-Forwarded-For from every untrusted socket peer; from trusted peers it walks
right-to-left and uses the first untrusted address. Caddy must overwrite or
append its observed client address and must not pass an unverified client header
as its authoritative address. X-Real-IP and Forwarded do not establish identity.
Disabling uvicorn's own rewriting preserves the original socket peer for this
check. Empty proxy configuration is appropriate for direct access.

Workers claim with `FOR UPDATE SKIP LOCKED` (ADR-0019). Run
`python -m wildfirebg_api.worker` with one or more independent processes, on one machine or
several that reach the same PostgreSQL. The rules for several workers:

- **Heartbeat.** A claim sets a lease of `WILDFIRE_LEASE_SECONDS` (45 s). While the engine runs,
  a background thread renews the lease every third of that time, only for its own lease token. A
  failed renewal is logged and retried; the engine is not killed. A worker that stops renewing
  (crashed, asleep, offline) loses its run within about a minute: the next worker iteration of any
  worker requeues it. A lease that has run out is never revived.
- **Attempt limit.** Each claim counts. An expired run goes back to the queue while it has had
  fewer than `WILDFIRE_MAX_ATTEMPTS` claims (3), and after that it fails with `engine_error`, so no
  run retries for ever.
- **GPU first.** A worker claims only runs queued for at least `WILDFIRE_WORKER_CLAIM_DELAY_S`
  seconds. The always-on CPU worker uses a few seconds, a GPU worker uses 0. A requeued run keeps
  its original queue time and is not delayed again.
- **Landscape-aware claims.** A worker claims only runs for landscapes it can serve: both rasters
  exist and their SHA-256 match the `checksums` pinned in `manifest.json`. The list is re-read every
  `WILDFIRE_LANDSCAPE_REFRESH_S` seconds (hashing reads the rasters, so not per claim). The check
  **fails closed**: a mismatch (`landscape_checksum_mismatch`), a missing, null or malformed
  `checksums` (`landscape_checksum_missing`) or an unreadable manifest or raster
  (`landscape_unreadable`) leaves that landscape out and logs it; the others are unaffected. The first
  root with both rasters wins an id, as in the API's listing, so the two never disagree about which
  copy counts. A worker with nothing to serve claims nothing and logs one `no_servable_landscape`
  warning per refresh.
- **Names.** `runs.worker` and `runs.attempts` (migration `0004_queue_workers.sql`) are for
  operators and the distribution test (T-038). Neither is in an API response.

Each claim gets its own output directory and token; a late worker cannot publish a newer
attempt's results.

### Run outputs (ADR-0019)

Outputs are stored in PostgreSQL, so a worker on any machine can finish a run and
the API can serve it. Migration 0003 adds `run_outputs(run_id, name, content,
stored_at)`.

- When the engine succeeds, the worker reads a fixed allowlist of files from its
  attempt directory (`burn_probability.tif`, `run_manifest.json`), never a
  directory listing. A missing file, or one larger than
  `WILDFIRE_MAX_OUTPUT_BYTES`, fails the run with `engine_error`.
- One more name is optional: `arrival_time_mean.tif` (ADR-0021, ADR-0024). It is stored when the
  engine wrote it and skipped when it did not; a run from an older engine still succeeds.
- The rows are inserted in the same transaction that marks the run `succeeded`,
  under the same lease condition. A worker that lost its lease stores nothing.
- After the outcome is recorded the worker deletes the attempt directory. The
  request file and the private engine log beside it are kept. Set
  `WILDFIRE_KEEP_RUN_FILES=1` to keep the directory as well.
- Each worker sweeps at most once every ten minutes: a succeeded run older than
  `WILDFIRE_OUTPUT_RETENTION_HOURS` becomes `expired` and its outputs are deleted,
  in one statement. The result routes of an expired run answer `409 run_not_ready`.
- Runs that succeeded before migration 0003 have no stored output. Their download
  routes answer `503 service_unavailable`. There is no backfill.

Outputs are served only for succeeded runs. The id must match a server-generated
run id and exist in PostgreSQL. The API looks a file up by that id and a fixed
file name; it does not read `WILDFIRE_RUNS_DIR`. A succeeded run without a stored
output answers `503 service_unavailable`. Configure proxy client-address trust
explicitly when deploying; arbitrary forwarded headers are not accepted by this
service.

Engine exits 2, 3 and 5 map to `engine_error`, exit 4 to `limit_exceeded`; unknown
exits and timeouts also map to `engine_error`. Exit 2 logs `engine_validation_bug`
because the API already validated the input. This follows the approved HTTP
contract clarification and the T-006 brief. No contract was edited here.

## Tests

```sh
cd api
ruff check .
pytest -q
```

Tests use real PostgreSQL locking and a test-only fake engine. Set
`WILDFIRE_TEST_DATABASE_URL` to a dedicated test database where the user can create
schemas, or put PostgreSQL's `initdb` and `pg_ctl` on PATH / set `PG_BIN` to their
directory. The fixture otherwise finds the Ubuntu runner's PostgreSQL binaries
and starts a temporary loopback-only cluster. Windows local setup uses portable
PostgreSQL 16 under `.venv/postgres/pgsql/bin`. No GPU or engine executable is used.
Each test has an isolated schema and generated 4x4 georeferenced landscape.

`test_api.py` covers route behavior, every stable error, validation, coordinate
conversion, seeds, file paths and UTC timestamps. `test_queue_worker.py` exercises
concurrent claims, lease recovery, stale completions and fake engine failures.
`test_contract.py` checks documented methods/routes/codes against OpenAPI.

## Real CPU prototype

Build the engine as described in sim/README.md (or set WILDFIRE_ENGINE_BIN to an
existing build). Use the committed 64x64 landscape for a fast integration check:

```sh
# From the repository root, with the API virtual environment active:
export WILDFIRE_ENGINE_BIN="$PWD/sim/build/wildfire-sim"
export WILDFIRE_ENGINE_CONFIG="$PWD/config/spread_model.yaml"
export WILDFIRE_LANDSCAPES_DIR="$PWD/sim/tests/fixtures"
export WILDFIRE_RUNS_DIR="$PWD/runs"
# Also configure WILDFIRE_DATABASE_URL and both development CORS origins.
python -m wildfirebg_api.queue
uvicorn wildfirebg_api.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers
# Another terminal with the same environment:
python -m wildfirebg_api.worker
```

On PowerShell use `$env:WILDFIRE_ENGINE_BIN='C:/absolute/path/wildfire-sim.exe'`
and the equivalent `$env:` assignments for the other values. Paths with spaces
are safe; commands are argument lists with no shell. Working directory is the
configured model file's parent. The child receives only PATH, system directory,
temporary directory and locale variables; credentials and application secrets
are not inherited.

The real adapter writes request JSON and a private engine log beside each attempt
directory, so `--out` stays empty before invocation. The log captures stderr plus
the final stdout summary, preserving engine-native error names without returning
them to clients. The API exposes only the stored outputs for successful runs: the probability TIFF,
the run manifest and, when stored, the arrival-time TIFF (`GET /v1/runs/{id}/arrival_time.tif`, an
optional `arrival_time_url` in the result; ADR-0024). The arrival-time file answers
`404 run_not_found` when a run has none.

From api/, opt into the actual binary check (unit tests otherwise skip it):

```sh
WILDFIRE_ENGINE_BIN=/absolute/path/wildfire-sim pytest -q -m engine
```

The marked integration test uses `landscape_small`, a seeded centre-cell request,
the real PostgreSQL queue, and HTTP routes to verify a valid 64x64 float32 result.
Stub executable tests separately prove all exits, actual process termination,
empty output, fixed cwd, scrubbed environment and server-derived command paths.

For the web prototype, start Vite with
`VITE_API_BASE_URL=http://127.0.0.1:8000` and allow its origin via
`WILDFIRE_CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173`.
The small synthetic tile is around 41.96810 N, 24.59810 E; zoom in before selecting
an ignition. It is artificial terrain at an arbitrary geographical location.
The landscape endpoint has no bounds yet, so the UI cannot highlight this extent.

## Public cluster telemetry

Migration 0005 adds a registry and retained successful-run summaries. Run migrations
before upgrading APIs and workers. Set a different `WILDFIRE_WORKER_PUBLIC_NAME`
on each worker to enable presence. Choose labels intended for public display;
syntax validation cannot determine whether a label is a private hostname. Empty
means no public identity, with no fallback to the internal worker name.

A dedicated thread announces every 15 seconds through idle polling and blocking
engine calls. A worker is offline at 45 seconds; responses may be cached for five
seconds. Heartbeats disclose availability for seven days. Duplicate live labels
are rejected with `public_worker_name_conflict`; an offline process may be
replaced. Registry errors do not renew run leases or prevent computation.

`GET /v1/workers` and `GET /v1/stats` expose only public labels and verified engine
metrics. Device stays unknown until a successful run verifies it. Successful
summaries survive output expiry; legacy missing metrics remain unknown and do
not become requested-member counts or elapsed compute times. Renaming splits
history. Run metadata snapshots the public label on each claim and reports queue
position and elapsed timings as defined in `docs/api.md`.

The existing raw manifest route still serves the engine artifact. The real engine
manifest contains request/config/landscape hashes, version, commit, timing and
device, with no worker hostname, connection string or scratch path. Do not add
private diagnostics to that artifact; changing its public shape needs an ADR.

## Submission retries

Clients may send one `Idempotency-Key` with `POST /v1/runs` to recover a lost
response without queueing another run for 24 hours. Same key/payload returns the
same id/seed; a conflicting payload gets 409 `invalid_request`. See ADR-0017 and
`docs/api.md`. Run `python -m wildfirebg_api.queue` before starting the upgraded
API: migration 0002 adds the PostgreSQL key reservations and preserves existing runs.
