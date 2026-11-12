# T-046: Queue rules for remote workers: heartbeat, attempt limit, GPU first

- **Status:** Blocked (by T-045)
- **Owner:** agent:claude (lane takeover from Codex on 12 November; Codex reviews)
- **Sprint:** 1
- **Depends on:** T-045 (same files; migration order)
- **Linear issue:** WIL-84
- **Related ADRs:** ADR-0019 (sections 3, 4, 5, 7), ADR-0018
- **Branch:** `feat/T-046-queue-rules-for-remote-workers`

**Assignment, 12 November 2026.** The maintainer asked for more of the remaining work to go to
Claude Code. This task moves from Codex to Claude Code as a lane takeover
(`agents/README.md`, "Assignment from 12 November"). Codex reviews the pull request before it is
merged. Scope and acceptance criteria are unchanged.

## Goal

Several workers on different machines share the queue safely: a dead worker is noticed within
about a minute, no run retries for ever, a GPU worker gets a run before the CPU worker, and a
worker never claims a run for a landscape it cannot serve. ADR-0019 decides each rule.

## Scope

**In scope**

- `api/migrations/0004_queue_workers.sql` and its entry in `Queue.migrate()`.
- `api/wildfirebg_api/queue.py`, `worker.py`, `landscapes.py` (a checksum check), `settings.py`,
  tests.
- `api/README.md`, `.env.example` (five new variables).

**Out of scope**

- Any change to `docs/api.md` or to a route. The worker name and the attempt count are internal.
- Deployment files (T-014). `web/`, `sim/`.
- A queue timeout for runs that no worker can take. The VM always runs a CPU worker.

## Acceptance criteria

- [ ] Migration `0004_queue_workers.sql` adds `runs.attempts integer NOT NULL DEFAULT 0` and `runs.worker text`. Additive, can be applied twice.
- [ ] **Heartbeat:** a claim sets a lease of `WILDFIRE_LEASE_SECONDS` (default 45). While the engine runs, the worker renews the lease every third of that time, only for its own lease token. A test shows a run with a renewing worker is not requeued, and a run whose worker stopped renewing is requeued after the lease.
- [ ] **Attempt limit:** each claim increments `attempts`. An expired run is requeued while `attempts < WILDFIRE_MAX_ATTEMPTS` (default 3); after that it becomes `failed` with `engine_error`. A test drives a run through three abandoned attempts.
- [ ] **Worker name:** `WILDFIRE_WORKER_NAME` (default: host name) is stored in `runs.worker` on claim and written in the `run_finished` log line. It does not appear in any API response.
- [ ] **GPU first:** a worker claims only runs queued for at least `WILDFIRE_WORKER_CLAIM_DELAY_S` seconds (default 0). A test with two workers (delay 0 and delay 3) shows the delay-0 worker gets a fresh run.
- [ ] **Landscape-aware claims:** a worker claims only runs whose `landscape_id` is in its list of servable landscapes: both rasters exist and their SHA-256 match `checksums` in the landscape's `manifest.json`. The list is refreshed every ten minutes. A mismatch logs `landscape_checksum_mismatch` and leaves that landscape out. Tests cover a missing landscape and a mismatch.
- [ ] Two worker processes against one PostgreSQL never run the same run twice at the same time (existing guarantee, still tested).
- [ ] `ruff check .` and `pytest -q` pass. CI is green. The local stack still completes a run.

## How to test

```
cd api
ruff check .
pytest -q
```

- Heartbeat tests must not sleep for 45 s. Make the lease length and the renew interval
  parameters and use sub-second values in tests.
- "Stopped renewing": start the renewal, stop it, move `lease_until` into the past, call
  `requeue_expired`, assert `queued` and `attempts = 1`.
- Attempt limit: repeat claim and expiry three times, then assert `failed`, `error.code` equal to
  `engine_error`, and `finished_at` set.
- Claim delay: insert a run, call `claim` with delay 3 (expect none), then with delay 0 (expect
  the run).

## Notes for the agent

- **Renewal while the engine runs.** `Engine.run` blocks in `subprocess.run`. Renew from a small
  background thread started before the engine call and stopped in a `finally`. The renewal is one
  `UPDATE ... WHERE id = %s AND lease_token = %s AND state = 'running'`. Use its own connection.
  If a renewal fails (network down), log it and keep trying; do not kill the engine. When the
  engine ends, `finish` decides: it fails if the lease was lost, and the outputs are discarded
  (T-045).
- **Lease versus engine timeout.** Today the lease is `max(300, engine_timeout + 30)`. After this
  task the lease is short and the heartbeat keeps a long run alive. A run on the CPU worker may
  take 50 s for 1000 steps (`docs/demo.md`); the heartbeat must cover that.
- **Requeue statement.** Two outcomes in one sweep: requeue where `attempts < max`, fail where
  `attempts >= max`. Two statements in one transaction are fine. Workers may be configured with
  different limits by mistake; the statement uses the caller's value, which is harmless.
- **Claim statement.** Add `AND created_at <= CURRENT_TIMESTAMP - %s * interval '1 second'` and
  `AND request->>'landscape_id' = ANY(%s)` to the inner `SELECT ... FOR UPDATE SKIP LOCKED`, and
  set `attempts = attempts + 1, worker = %s` in the `UPDATE`. A requeued run keeps its old
  `created_at`, so it is not delayed again. That is intended.
- **Checksums.** A landscape `manifest.json` has `"checksums": {"elevation.tif": "<sha256>",
  "fuel.tif": "<sha256>"}` (see `data/landscapes/kresna/manifest.json`). Compute SHA-256 of each
  raster once per refresh, not per claim. The API's listing (`Landscapes.all`) keeps its current
  behaviour; the checksum check is for the worker's claim list. Put the check in `landscapes.py`
  so both can use it later.
- **Empty list.** A worker with no servable landscape claims nothing and logs one warning per
  refresh. It must not crash-loop.
- The numbers recorded by T-038 (the distribution test) will read `runs.worker`. Keep the column.

## Done when

Definition of done holds, the criteria above are met, and the checkpoint names the next task
(T-014).
