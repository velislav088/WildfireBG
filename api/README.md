# api: job API

Python 3.12 or later, FastAPI, Pydantic v2 and a PostgreSQL 16 queue.
See the [HTTP API contract](../docs/api.md).

Third-party clients: [API guide](../docs/api-guide.md), with curl and Python
examples, limits, versioning and the remaining public deployment checks.

Implements the v1 routes, strict validation, spatial ignition lookup, server seeds,
PostgreSQL queue, leases, rate limiting and output serving. API tests use a
`FakeEngine`. The running service uses `SubprocessEngine` to invoke the CPU or
CUDA CLI. `/v1/health` discovers the binary's version and returns 503 when the binary
or database cannot be reached.

## Setup and run

For a managed local database, use the
[native launcher](../docs/runbook.md#run-the-demo-locally). For a separate API and
worker, build the [engine](../sim/README.md), create a PostgreSQL 16 database,
then create a virtual environment from the repository root:

```sh
python -m venv api/.venv
source api/.venv/bin/activate
python -m pip install -e 'api[dev]'
```

In PowerShell, activate the environment with `./api/.venv/Scripts/Activate.ps1`
instead of `source`.

Use [`api/.env.example`](.env.example) as a template for your shell environment.
Set `WILDFIRE_DATABASE_URL` for the database and a user that can apply migrations.
Set `WILDFIRE_ENGINE_BIN` to your built executable. On Windows, the Release
build in the runbook puts it at `sim/build/Release/wildfire-sim.exe`.
Set `WILDFIRE_LANDSCAPES_DIR=./sim/tests/fixtures` to use the committed
64 × 64 `landscape_small` landscape.

The API reads the process environment. Relative paths resolve from the working
directory. With the virtual environment active, run these from the repository root:

```sh
python -m wildfirebg_api.queue  # applies repeatable schema migrations (0001 to 0005)
uvicorn wildfirebg_api.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers
# Separate terminal, same environment:
python -m wildfirebg_api.worker
```

Check `/v1/health`. Swagger UI is at `/docs` and the OpenAPI JSON is at
`/openapi.json`. An unreachable engine binary fails runs with `engine_error`.
To use the map, set `WILDFIRE_CORS_ORIGINS` to the exact web origin before
starting the API. Then start [Vite with the local API URL](../web/README.md#run).

## Environment

| Variable | Default / purpose |
| --- | --- |
| `WILDFIRE_DATABASE_URL` | PostgreSQL connection string. See `api/.env.example` for the local defaults |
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
| `WILDFIRE_ENGINE_DEVICE` | `cpu`. Use `cuda` to require CUDA or `auto` to try CUDA with CPU fallback when CUDA is unavailable |
| `WILDFIRE_ENGINE_TIMEOUT_S` | `120`; positive finite deadline; child is killed and waited for on timeout |
| `WILDFIRE_MAX_GRID_CELLS` | `512`; maximum length of either grid dimension |
| `WILDFIRE_MAX_ENSEMBLE` | `2000`; operator may reduce the HTTP contract cap |
| `WILDFIRE_RATE_LIMIT_PER_HOUR` | `30` successful submissions per client. A client is one IPv4 address or one IPv6 `/64` network, which is also what the run stores |
| `WILDFIRE_REQUEST_LIMIT_PER_MINUTE` | `1800`; requests of any kind per client per minute, in bursts of up to a sixth of that, kept in the API process's memory. Above it: `429 rate_limited` with the seconds to wait in `Retry-After`. `0` turns it off |
| `WILDFIRE_MAX_QUEUED_RUNS` | `100`; with this many runs queued, a new submission gets `503 service_unavailable` with `Retry-After: 60`. A replay of an idempotency key still works |
| `WILDFIRE_CLIENT_ADDRESS_RETENTION_HOURS` | `24`; a worker replaces the client address of a finished run older than this with `forgotten` |
| `WILDFIRE_MAX_REQUEST_BODY_BYTES` | `65536`; positive maximum received HTTP body bytes |
| `WILDFIRE_TRUSTED_PROXIES` | empty; comma-separated IP addresses/CIDRs for trusted proxies only |
| `WILDFIRE_CORS_ORIGINS` | `http://localhost:5173`; comma-separated origins |

Each landscape directory has `manifest.json`, `fuel.tif` and `elevation.tif` as
specified in the [engine interface](../docs/engine-interface.md). The API uses manifest dimensions, name
and cell size, validates manifest CRS/dimensions against the fuel raster, and uses
that CRS and the fuel raster's affine transform to map WGS84 clicks to
cells. Fuel code 0 and nodata cells are not burnable. It does not read model
coefficients or change model parameters.
Result `grid.origin` and landscape `origin` identify the north-west outer corner.
Both responses supply WGS 84 `bounds` for display.

Submissions use a transaction-scoped per-client lock for atomic rate checks.
The rolling one-hour window is shared by API processes through PostgreSQL.
Exhaustion returns `429 rate_limited` with a conservative `Retry-After: 3600`
(seconds), also exposed to browsers through CORS. Invalid or over-cap requests
never create a queue row or invoke the engine. The v1 schema caps a run at 2,000
members and 1,000 steps. Operators can lower the ensemble cap and configure
the rate and grid limits.

Received bodies above the byte cap return `422 limit_exceeded` in the existing
error envelope before JSON parsing or queueing, including chunked bodies and
missing or misleading Content-Length headers. A body exactly at the cap is
accepted if valid. CORS returns allow-origin only for configured exact origins;
configure the public web origin without a wildcard. Body-limit errors include
the same CORS headers so the web app can translate the stable error code.

Behind Caddy, bind the API to a private/loopback listener, start uvicorn with
`--no-proxy-headers`, and set `WILDFIRE_TRUSTED_PROXIES` to Caddy's actual
socket IP or CIDR. Do not trust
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
  failed renewal is logged and retried; the engine is not killed. If the database is unreachable
  the worker loop logs `worker_loop_failed`, retries with a backoff of 1 s doubling to 15 s and
  never exits; a result that cannot be stored before the lease runs out is dropped and the run
  is requeued. A worker that stops renewing
  (crashed, asleep, offline) loses its run once the lease expires. On its next
  queue iteration, an available worker handles the expired claim. A lease that
  has run out is never revived.
- **Attempt limit.** Each claim counts. An expired run goes back to the queue while it has had
  fewer than `WILDFIRE_MAX_ATTEMPTS` claims (3), and after that it fails with `engine_error`, so no
  run retries for ever.
- **GPU first.** A worker claims only runs queued for at least `WILDFIRE_WORKER_CLAIM_DELAY_S`
  seconds, counted from `runs.queued_at`: the time the run was submitted or, after a lease expired,
  the time it was requeued. The always-on CPU worker uses a few seconds, a GPU worker uses 0. A
  requeued run is delayed again, so a surviving GPU worker is first to take over a run from a dead
  one. Fair order still follows `created_at`.
- **Landscape-aware claims.** A worker claims only runs for landscapes it can serve: both rasters
  exist and their SHA-256 match the `checksums` pinned in `manifest.json`. The list is re-read every
  `WILDFIRE_LANDSCAPE_REFRESH_S` seconds (hashing reads the rasters, so not per claim). The check
  **fails closed**: a mismatch (`landscape_checksum_mismatch`), a missing, null or malformed
  `checksums` (`landscape_checksum_missing`) or an unreadable manifest or raster
  (`landscape_unreadable`) leaves that landscape out and logs it; the others are unaffected. The first
  root with both rasters and a manifest supplies each ID. The API lists that copy,
  and the worker verifies its checksums before claiming runs. A worker with nothing
  to serve claims nothing and logs one `no_servable_landscape`
  warning per refresh.
- **Names.** `runs.worker` and `runs.attempts` (migration `0004_queue_workers.sql`) are
  available in PostgreSQL for operator checks.

Each claim gets its own output directory and token; a late worker cannot publish a newer
attempt's results.

### Run outputs (ADR-0019)

Outputs are stored in PostgreSQL, so a worker on any machine can finish a run and
the API can serve it. Migration 0003 adds `run_outputs(run_id, name, content,
stored_at)`.

- On success the worker reads `burn_probability.tif` and `run_manifest.json`
  from its attempt directory. It also stores `arrival_time_mean.tif` when the
  engine wrote it. Missing required files or any file larger than
  `WILDFIRE_MAX_OUTPUT_BYTES` fail the run with `engine_error`.
- The rows are inserted in the same transaction that marks the run `succeeded`,
  under the same lease condition. A worker that lost its lease stores nothing.
- After the outcome is recorded the worker deletes the attempt directory. The
  request file and the private engine log beside it are kept. Set
  `WILDFIRE_KEEP_RUN_FILES=1` to keep the directory as well.
- Each worker sweeps at most once every ten minutes: a succeeded run older than
  `WILDFIRE_OUTPUT_RETENTION_HOURS` becomes `expired` and its outputs are deleted,
  in one statement. The result routes of an expired run answer `409 run_not_ready`.
- Runs that succeeded before migration 0003 have no stored output or backfill.
  Their required downloads return `503 service_unavailable`. The arrival-time
  download returns `404 run_not_found` for any succeeded run without that file.

Outputs are served only for succeeded runs. The id must match a server-generated
run id and exist in PostgreSQL. The API looks a file up by that id and a fixed
file name. `WILDFIRE_RUNS_DIR` is worker scratch space.

Engine exits 2, 3 and 5 map to `engine_error`, exit 4 to `limit_exceeded`; unknown
exits and timeouts also map to `engine_error`. Exit 2 logs `engine_validation_bug`
because the API already validated the input.

## Tests

With the virtual environment active:

```sh
cd api
ruff check .
python -X utf8 -m pytest -q
```

Tests use real PostgreSQL locking and a test-only fake engine. Set
`WILDFIRE_TEST_DATABASE_URL` to a dedicated test database where the user can create
schemas, or put PostgreSQL's `initdb` and `pg_ctl` on PATH / set `PG_BIN` to their
directory. The fixture can also find binaries under `/usr/lib/postgresql/*/bin`
on Linux or `.venv/postgres/pgsql/bin` relative to `api/` on Windows. It starts
a temporary loopback-only cluster when it finds the binaries. Each test that needs
the queue gets an isolated schema. API tests using the shared setup fixture use
a generated 4 × 4 landscape. The real CPU engine test is opt-in.

`test_api.py` covers route behavior, every stable error, validation, coordinate
conversion, seeds, file paths and UTC timestamps. `test_queue_worker.py` exercises
concurrent claims, lease recovery, stale completions and fake engine failures.
`test_contract.py` uses the same PostgreSQL fixture. It checks the documented
methods, routes and error codes against OpenAPI. From `api/`, run
`python -X utf8 -m pytest -q tests/test_contract.py`.

## Engine integration

On PowerShell, set paths with assignments such as
`$env:WILDFIRE_ENGINE_BIN='C:/absolute/path/wildfire-sim.exe'`. Paths with spaces
are safe because the worker passes an argument list directly to the engine.
The working directory is the configured model file's parent. The child receives
only PATH, system directory, temporary directory and locale variables.

The real adapter writes request JSON and a private engine log beside each attempt
directory, so `--out` stays empty before invocation. The log captures stderr plus
the final stdout summary, preserving engine-native error names without returning
them to clients. The API exposes only the stored outputs for successful runs: the probability TIFF,
the run manifest and, when stored, the arrival-time TIFF (`GET /v1/runs/{id}/arrival_time.tif`, an
optional `arrival_time_url` in the result; ADR-0024). The arrival-time file answers
`404 run_not_found` when a run has none.

From `api/`, set `WILDFIRE_ENGINE_BIN` to the absolute path of the built
CPU executable and run:

```sh
python -m pytest -q -m engine
```

The marked integration test uses `landscape_small`, a seeded centre-cell request,
the real PostgreSQL queue, and HTTP routes to verify a valid 64x64 float32 result.
Stub executable tests separately prove all exits, actual process termination,
empty output, fixed cwd, scrubbed environment and server-derived command paths.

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
same ID and seed. A conflicting payload gets `409 invalid_request`. See the
[HTTP API contract](../docs/api.md#post-v1runs). Migration
`0002_idempotency.sql` adds the key reservations and preserves existing runs.
