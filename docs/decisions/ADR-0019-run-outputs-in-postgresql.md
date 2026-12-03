# ADR-0019: Run outputs in PostgreSQL, and queue rules for remote workers

- **Status:** Accepted
- **Date:** 2026-11-10
- **Deciders:** velislav088 (decision M-04 delegated to the CTO role in the planning session of
  10 November 2026)
- **Amends:** ADR-0009 (the clause "Results are files under the runs directory. The database
  holds metadata and paths only.")
- **Related:** ADR-0015, ADR-0017, ADR-0018, `docs/api.md`, `docs/deploy-handoff.md`,
  T-045, T-046

## Context

ADR-0018 puts the API on a VM and GPU workers on other machines. Reading `api/wildfirebg_api/`
on `main` (37061e0) shows four gaps for that topology:

1. A worker writes `burn_probability.tif` and `run_manifest.json` to its own disk, and the API
   serves files from its own disk. A remote worker's outputs never reach the API.
2. Workers claim the oldest queued run. Nothing prefers a GPU worker over the CPU worker.
3. An expired lease returns the run to `queued` without a limit, and the lease is at least 300 s,
   so a run whose worker died looks "running" for five minutes and can be retried for ever.
4. Each worker resolves `landscape_id` from its own disk. A worker without a landscape, or with
   rasters that fail the checksum, fails every run it claims for that landscape.

## Decision

### 1. Outputs are stored in PostgreSQL

- A new table holds the output files of a succeeded run:
  `run_outputs(run_id, name, content bytea, stored_at)`, primary key `(run_id, name)`, foreign key
  to `runs` with `ON DELETE CASCADE`.
- `name` comes from a fixed allowlist in the code: `burn_probability.tif` and `run_manifest.json`
  today. A worker never uploads a directory listing.
- The worker reads the engine's output files, then in **one transaction** inserts the rows and
  marks the run `succeeded`. The state change keeps its existing condition (same lease token,
  lease not expired). If the condition fails, the transaction is rolled back and the outputs are
  discarded. A run is therefore never `succeeded` without its outputs, and a late worker never
  overwrites another worker's result.
- A file larger than `WILDFIRE_MAX_OUTPUT_BYTES` (default 16 MiB) fails the run with
  `engine_error`. A 512 × 512 float32 raster is about 1 MiB.
- The API serves `GET /v1/runs/{id}/burn_probability.tif` and `GET /v1/runs/{id}/manifest` from
  this table, and reads the `device` of `GET /v1/runs/{id}` from the stored manifest. A succeeded
  run with no stored output answers `503 service_unavailable`, as a missing file does today.
- After the outcome is recorded, the worker deletes its local attempt directory. Setting
  `WILDFIRE_KEEP_RUN_FILES=1` keeps it for debugging.

### 2. Retention uses the existing `expired` state

- A succeeded run whose `finished_at` is older than `WILDFIRE_OUTPUT_RETENTION_HOURS`
  (default 168) moves to `expired`, and its `run_outputs` rows are deleted, in one statement.
- `expired` is already a run state in contract v1. Its result routes answer `409 run_not_ready`,
  which is what v1 says for every state other than `succeeded`.
- Every worker runs this sweep at most once every ten minutes. It is idempotent.

### 3. Lease heartbeat and attempt limit

- A claim sets a short lease (`WILDFIRE_LEASE_SECONDS`, default 45). While the engine runs, the
  worker renews the lease every third of that time. A worker that dies, sleeps or loses the
  network stops renewing, and the run is requeued within about a minute.
- `runs.attempts` counts claims. A run whose lease expired is requeued while
  `attempts < WILDFIRE_MAX_ATTEMPTS` (default 3). After that it becomes `failed` with
  `engine_error`. No run waits or retries for ever.
- `runs.worker` records the name of the worker that last claimed the run
  (`WILDFIRE_WORKER_NAME`, default: the host name). It is internal: it appears in logs and in the
  database, not in the API.

### 4. GPU first, by a claim delay

- A worker claims only runs that have been queued for at least `WILDFIRE_WORKER_CLAIM_DELAY_S`
  seconds (default 0). The CPU worker on the VM sets 3. GPU workers keep 0.
- With a GPU worker idle, it takes the run within its one-second poll. With no GPU worker, or a
  busy one, the CPU worker takes the run after the delay. No priority column, no heartbeat table.
- Addendum (3 Dec, WIL-70): the delay counts from `runs.queued_at` (migration 0006), set at
  submission and again when an expired run is requeued, not from `created_at`. Measured on the
  real stack, a run requeued after a GPU worker died was older than the delay, so the CPU worker
  raced the surviving GPU worker and sometimes won. Claim order still follows `created_at`.

### 5. Landscape-aware claims

- At start, and then every ten minutes, a worker lists the landscapes it can serve: both rasters
  exist and their SHA-256 checksums match the landscape's `manifest.json`. A mismatch is logged as
  `landscape_checksum_mismatch` and that landscape is left out.
- A worker claims only runs whose `landscape_id` is in its list.

### 6. Contract impact

No route, payload, status code or error code changes. Two sentences of `docs/api.md` change so
that the text stays true:

- "Serve the output files from the run directory. The path is derived from the run id, never from
  user input (no path traversal)." becomes "Serve the stored output files of the run. They are
  looked up by run id and a fixed file name, never by a path from user input."
- The description of `expired` is added to `GET /v1/runs/{id}`: "A succeeded run becomes
  `expired` when its outputs are removed after the retention period."

This ADR is the approval for those two edits and for no other change to `docs/api.md`.

### 7. Database migrations

Additive only, in this order: `0003_run_outputs.sql` (T-045), `0004_queue_workers.sql` (T-046).
`python -m wildfirebg_api.queue` applies them before the API or a worker starts.

## Consequences

- A remote worker needs one thing: a PostgreSQL connection. The same code path serves the VM
  worker, the laptop and the homelab.
- Completion is atomic, which is simple to explain in the report (distributed applications).
- The database grows by about 1 MiB per succeeded run until retention removes it. At the public
  rate limit this stays in the low gigabytes on a 40 GB disk. The runbook has a disk check.
- Database dumps may leave out the `run_outputs` data to stay small; results are reproducible
  from the request and seed.
- Runs that succeeded before the migration keep their files on disk and lose their download.
  This affects local development databases only: production starts empty.
- With no GPU worker online, every run waits the claim delay (3 s) before the CPU worker starts.

## Alternatives considered

- **A shared or synced directory over the tailnet.** Fragile on a Windows laptop that sleeps, and
  completion would not be atomic with the state change.
- **An upload endpoint on the API.** Needs worker authentication and a new route; the worker
  already has a database connection.
- **Object storage.** A second service and a second credential for one megabyte per run.
- **A priority column or a worker registry for GPU preference.** More schema and more failure
  modes than a claim delay.
