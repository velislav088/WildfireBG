# T-045: Store run outputs in PostgreSQL

- **Status:** Done; PR #127 merged, main CI green (review closeout on 13 November)
- **Owner:** agent:claude (lane takeover from Codex on 12 November; Codex reviews)
- **Sprint:** 1
- **Depends on:** none
- **Linear issue:** WIL-83
- **Related ADRs:** ADR-0019 (sections 1, 2, 6, 7), ADR-0018, ADR-0009
- **Branch:** `feat/T-045-run-outputs-in-postgresql`

**Assignment, 12 November 2026.** The maintainer asked for more of the remaining work to go to
Claude Code. This task moves from Codex to Claude Code as a lane takeover
(`agents/README.md`, "Assignment from 12 November"). Codex reviews the pull request before it is
merged. Scope and acceptance criteria are unchanged.

## Goal

A worker on any machine can finish a run, and the API on the VM can serve its result. Today a
worker writes the output files to its own disk (`worker.py`) and the API reads its own disk
(`service.py`, `Service.file`), so a remote worker's results never arrive. ADR-0019 decides the
fix: outputs are stored in PostgreSQL, in the same transaction that marks the run `succeeded`.

## Scope

**In scope**

- `api/migrations/0003_run_outputs.sql` and its entry in `Queue.migrate()`.
- `api/wildfirebg_api/queue.py`, `worker.py`, `service.py`, `main.py`, `settings.py`, tests.
- `api/README.md`, `.env.example` (three new variables).
- The two wording edits to `docs/api.md` that ADR-0019 section 6 approves. Copy the text from
  the ADR. Nothing else in that file.

**Out of scope**

- Lease heartbeat, attempt limit, worker name, claim delay, landscape-aware claims: T-046.
- Any route, payload, status code or error code change.
- `web/`, `sim/`, `deploy/`.

## Acceptance criteria

- [x] Migration `0003_run_outputs.sql` creates `run_outputs(run_id, name, content bytea, stored_at)` with primary key `(run_id, name)` and a cascading foreign key to `runs`. It is additive and can be applied twice. `python -m wildfirebg_api.queue` applies it.
- [x] On success the worker inserts `burn_probability.tif` and `run_manifest.json` (a fixed allowlist of names) and marks the run `succeeded` in one transaction. If the lease condition fails, nothing is stored. A test proves both cases.
- [x] A file larger than `WILDFIRE_MAX_OUTPUT_BYTES` (default 16777216) fails the run with `engine_error`.
- [x] `GET /v1/runs/{id}/burn_probability.tif` and `GET /v1/runs/{id}/manifest` return the stored bytes unchanged, with the same media types as before. `device` in `GET /v1/runs/{id}` is read from the stored manifest.
- [x] A succeeded run with no stored output answers `503 service_unavailable`.
- [x] Retention: a succeeded run older than `WILDFIRE_OUTPUT_RETENTION_HOURS` (default 168) becomes `expired` and its outputs are deleted, in one statement, run by the worker at most once every ten minutes. Result routes of an expired run answer `409 run_not_ready`. Tests cover it.
- [x] The worker removes its local attempt directory after the outcome is recorded, unless `WILDFIRE_KEEP_RUN_FILES=1`.
- [x] The API process no longer needs `WILDFIRE_RUNS_DIR` to serve results. A test serves a result with an empty runs directory.
- [x] `docs/api.md` carries exactly the two edits from ADR-0019 section 6. The contract test passes.
- [x] `ruff check .` and `pytest -q` pass. CI is green. The local stack (`scripts/dev/demo.ps1`) still completes a run end to end.

## How to test

```
cd api
ruff check .
pytest -q
```

- The existing tests provision a private PostgreSQL (`api/tests/conftest.py`). Reuse it; do not
  add a second mechanism.
- Lease-lost case: claim a run, expire its lease by hand (set `lease_until` in the past), call the
  new finish with outputs, then assert the run is not `succeeded` and `run_outputs` is empty.
- Byte equality: store a fixture TIFF, fetch it through the route, compare SHA-256.
- End to end: `scripts/dev/demo.ps1 start`, submit one run in the browser, download the overlay.

## Notes for the agent

- `Queue.finish` is where the state change lives today. Keep its condition
  (`state = 'running' AND lease_token = %s AND lease_until > CURRENT_TIMESTAMP`) and put the
  inserts in the same transaction. `psycopg` commits on leaving the `with self.connect()` block;
  raise or roll back when the update matched no row.
- The worker reads a fixed allowlist of file names from its attempt directory. Never upload
  what a directory listing returns.
- `Service.metadata` reads `device` from the manifest. Keep its validation
  (`cpu`, or `cuda:` plus a name) and its tolerance of an old manifest without the field.
- Responses: return the bytes with `Response(content=..., media_type=...)`. The OpenAPI schema for
  both routes must stay as it is (the contract test compares it with `docs/api.md`).
- The contract test treats every backticked lowercase word after the "Error codes" heading of
  `docs/api.md` as an error code. The two approved edits are above that heading; keep it so.
- `expired` already exists in the `runs.state` check constraint (migration 0001) and in the web
  app's translations. No schema change is needed for the state itself.
- The retention sweep and `requeue_expired` are both housekeeping at the top of `Worker.once`.
  Keep them cheap: one statement each, and a timestamp in the worker for "at most every ten
  minutes".
- Runs that succeeded before this migration lose their download (ADR-0019, consequences). That is
  accepted. Do not write a backfill.

## Done when

Definition of done (`agents/shared/definition-of-done.md`) holds, the criteria above are met, and
the checkpoint names the next task (T-046).

## Review closeout, 13 November 2026

Codex reviewed PR #127; no blocking defects. API: 166 passed, 3 skipped, Ruff clean.
Main CI: https://github.com/velislav088/WildfireBG/actions/runs/43322452730 .
The outstanding browser check passed on the exact PR API with current main web in an
isolated Docker stack: synthetic `run_7de9d20ecd204e5d8f501514d8671023`, Kresna
`run_17671a4b9d8c48c28505dc6c2ee6b807`; both 500 members, 400 steps, 512x512 overlays,
no browser errors. The native launcher check is recorded in the implementation checkpoint.
Linear acceptance criteria checked and issue Done. Next: T-046.
