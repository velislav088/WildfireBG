# Checkpoint: 2026-12-03, claude, worker survives a database outage

- **Agent:** claude
- **Branch(es):** `fix/T-091-worker-survives-db-outage`
- **PR(s):** opened this session

## Done this session

- Cause of the exit: not the launcher check. `Worker.once()` called the queue (`requeue_expired`) without a guard, so the first `ConnectionTimeout` ended `main()`; `serve()` printed "Remote worker exited" and nothing restarted it. The public heartbeat was already guarded, which is why only `public_worker_heartbeat_failed` was logged first.
- `worker.py`: `run_forever` logs and retries with backoff 1 s to 15 s; `finish` is retried while the lease can still hold, then abandoned (lease rules unchanged).
- `remote_worker.py`: supervisor loop (10 s), `install-task` / `remove-task` (scheduled task at logon), `start` no longer refuses when PostgreSQL is unreachable.
- Tests in `api/tests/test_worker_outage.py` and `scripts/dev/test_remote_worker.py`; docs in `docs/runbook.md` and `api/README.md`.

## Decisions made or changed

- none (ADR-0019 unchanged)

## Contracts touched

- none

## Blockers and open questions

- Workers need a restart to pick this up; the API image is unaffected.
