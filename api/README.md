# api: job API

Python 3.12, FastAPI, Pydantic v2, PostgreSQL 16 queue (ADR-0009).
Owner: Codex. Contract: `docs/api.md`.

Implements the v1 routes, strict validation, spatial ignition lookup, server seeds,
PostgreSQL queue, leases, rate limiting and output serving. Unit tests inject a
test-only `FakeEngine`; production uses an unavailable adapter until T-006 lands.
Consequently `/v1/health` correctly returns 503 without the real adapter.

## Setup and run

From the repository root, create a virtual environment and install the package:

```sh
python -m venv api/.venv
# Activate api/.venv for your shell, then:
pip install -e 'api[dev]'
```

Use PostgreSQL 16. Copy the root `.env.example` values into your shell's environment
(the API does not load `.env` automatically). All relative paths resolve from the
working directory. Run the following from the repository root:

```sh
python -m wildfirebg_api.queue  # applies the idempotent 0001_init migration
uvicorn wildfirebg_api.main:app --host 127.0.0.1 --port 8000
# Separate terminal, same environment:
python -m wildfirebg_api.worker
```

Until T-006, the production worker marks jobs failed with `engine_error`; it never
silently produces fake simulation output. `/docs` exposes OpenAPI.

## Environment

| Variable | Default / purpose |
| --- | --- |
| `WILDFIRE_DATABASE_URL` | PostgreSQL connection string from `.env.example` |
| `WILDFIRE_ENV` | `production`; only `development` accepts client seeds |
| `WILDFIRE_LANDSCAPES_DIR` | `./data/landscapes`; one child directory per landscape |
| `WILDFIRE_RUNS_DIR` | `./runs`; output root, not a user-supplied path |
| `WILDFIRE_ENGINE_BIN` | `./sim/build/wildfire-sim`; reserved for T-006 |
| `WILDFIRE_ENGINE_CONFIG` | `./config/spread_model.yaml`; reserved for T-006 |
| `WILDFIRE_MAX_GRID_CELLS` | `512`; maximum rows and columns, as in the root example |
| `WILDFIRE_MAX_ENSEMBLE` | `2000`; operator may reduce the HTTP contract cap |
| `WILDFIRE_RATE_LIMIT_PER_HOUR` | `30` successful submissions per client address |
| `WILDFIRE_CORS_ORIGINS` | `http://localhost:5173`; comma-separated origins |

Each landscape directory has `manifest.json`, `fuel.tif` and `elevation.tif` as
specified in `docs/engine-interface.md`. The API uses manifest dimensions, name
and cell size, and the fuel raster's CRS/affine transform to map WGS84 clicks to
cells. Fuel code 0 and nodata cells are not burnable. It does not read model
coefficients or change model parameters.
Result `grid.origin` uses the north-west outer corner, matching T-007's explicit
assumption while the contract's corner wording remains unspecified.

Submissions use a transaction-scoped per-client lock for atomic rate checks.
Workers claim with `FOR UPDATE SKIP LOCKED`, with a 300-second lease. Expired
leases requeue on the next worker iteration. Each claim gets its own output
directory and token; a late worker cannot publish a newer attempt's results.
Run `python -m wildfirebg_api.worker` with one or more independent processes.
Keep a future real engine timeout below the lease, or add lease renewal in T-006.

Outputs are served only for succeeded runs. The id must match a server-generated
run id and exist in PostgreSQL. Paths use the stored id and lease token, with a
resolved-root containment check. Configure proxy client-address trust explicitly
when deploying; arbitrary forwarded headers are not accepted by this service.

Engine exit 2 maps to `invalid_request`, exit 4 to `limit_exceeded`, other exits
and timeouts to `engine_error`. This uses the HTTP stable code list; the maintainer
delegated resolution of the exit-3 mismatch with the engine document. No contract
was edited.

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
