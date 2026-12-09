# Checkpoint: 2026-11-13, claude, T-046 queue rules for remote workers

- **Agent:** claude, in `api/` as a lane takeover (`agents/README.md`, "Assignment from 12 November")
- **Session length:** part of the session that also did T-057 and T-058
- **Sprint:** 1
- **Branch(es):** `feat/T-046-queue-rules-for-remote-workers`
- **PR(s):** the pull request that carries this file. Reviewer: Codex. Not merged.

## Done this session

T-045 was reviewed and merged by Codex before this started (#127), so this branches from `main`.

- **Migration `0004_queue_workers.sql`:** `runs.attempts integer NOT NULL DEFAULT 0` and
  `runs.worker text`. Additive, applied twice in a test. Registered in `Queue.migrate()`.
- **Heartbeat** (`Heartbeat` in `worker.py`, `Queue.renew`): a claim sets a lease of
  `WILDFIRE_LEASE_SECONDS` (45). A background thread renews it every third of that while the engine
  runs, with its own short database call, only for its own lease token. A failed renewal is logged and
  retried; the engine is not killed. A lease that has run out is never revived.
- **Attempt limit** (`Queue.requeue_expired(max_attempts)`): every claim counts. Below
  `WILDFIRE_MAX_ATTEMPTS` (3) an expired run is requeued; at the limit it fails with `engine_error`
  and `finished_at` set. Two statements in one transaction.
- **Worker name:** `WILDFIRE_WORKER_NAME` (default: host name) is stored in `runs.worker` on claim
  and written, with the attempt number, in the `run_finished` log line. No API response has it.
- **GPU first:** `claim` takes `claim_delay_s` and only runs queued for at least that long
  (`WILDFIRE_WORKER_CLAIM_DELAY_S`, default 0). A requeued run keeps its `created_at`, so it is not
  delayed again.
- **Landscape-aware claims:** `Landscapes.servable()` returns ids whose rasters exist and match
  `checksums` in the manifest. `claim` takes `landscapes` (None means any, an empty list means none).
  The worker re-reads the list every `WILDFIRE_LANDSCAPE_REFRESH_S` (600) seconds, logs
  `landscape_checksum_mismatch` per bad file, and logs one `no_servable_landscape` warning per
  refresh when it has nothing to serve.
- **Docs:** `api/README.md` (settings table and the queue rules), `.env.example` (five variables).
- The old lease, `max(300, engine timeout + 30)`, is gone: the heartbeat keeps a long run alive.

## Decisions made or changed

- **A fifth variable.** The brief says five new variables and names four
  (`LEASE_SECONDS`, `MAX_ATTEMPTS`, `WORKER_NAME`, `WORKER_CLAIM_DELAY_S`). The fifth is
  `WILDFIRE_LANDSCAPE_REFRESH_S`, because the refresh interval had to be a parameter for tests.
- **A manifest without `checksums` is not served (changed after Codex's review).** The first version
  served it, because it could not be checked. That let unverified rasters into the claim list, and ADR-0019
  requires both pins to match. The check now fails closed; the test tiles pin their checksums like the
  production manifests.
- **A renewal never revives an expired lease** (`lease_until > now` in the `UPDATE`). A worker that
  slept through its lease must not take a run back from the worker that was given it.
- **The attempt-limit failure has the same public message** as any engine failure ("Engine run
  failed"), so a client cannot tell a crashed worker from a failed engine, as ADR-0019 intends.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none (no route or field changed; `worker` and `attempts` are internal)
- `config/spread_model.yaml`: none

## Tests and checks

- `ruff check .` and `ruff format --check .`: clean.
- `pytest -q`: 187 passed, 3 skipped (166 and 3 before). New `tests/test_queue_rules.py`: 21 tests
  for the migration, claim counting and naming, no worker name in any response, the log line,
  renewal outliving three leases, a worker that stopped renewing, renewal by the holder only and no
  revival, a failed renewal retried, three abandoned attempts failing, the configured limit,
  claim delay (fresh run to the delay-0 worker, an old run to the delayed one, a requeued run not
  delayed again), landscape filtering, three workers never taking the same run, checksum match and
  mismatch, missing rasters, the refresh schedule and an empty list warning once. Lease lengths in
  the heartbeat tests are 0.3 to 0.6 s, so no test waits for 45 s.
- **Local stack:** `scripts/dev/demo.ps1 start` in this worktree, then a real 500-member,
  400-step run on `synthetic-01`: `succeeded` on `cuda:NVIDIA GeForce RTX 5050 Laptop GPU`, the
  1,048,862-byte TIFF downloaded, no `worker` or `attempts` in the response, and the worker log line
  read `"worker": "<worker>", "attempt": 1, "accepted": true`. The stack was stopped afterwards.
- **Not done:** a two-machine run (laptop and homelab against one PostgreSQL). That is T-024 and
  T-047, after T-014. A hard power cut of a worker mid-run is also theirs; here a stopped heartbeat
  is simulated.

## Review round 1 (Codex, on 9419f81): three findings, all fixed

1. **Fail closed on missing or invalid checksums.** `servable()` now excludes a landscape whose
   `checksums` is missing, null, a list or lacks a raster (`landscape_checksum_missing`). The fixtures
   (`make_tile`) pin their checksums.
2. **Extra-root fallback.** An id is marked seen only after both rasters exist, so an unbuilt primary
   copy no longer hides a verified copy in an extra root; a damaged first complete copy still blocks a
   later one, as in the API listing. Both layouts are tested.
3. **One unreadable landscape cannot stop the worker.** Non-object JSON, a garbled manifest, a
   permission error and a file removed during the refresh are logged (`landscape_unreadable`) and the
   landscape is left out. Related, found while writing the test: `Landscapes.get` loaded every
   landscape to find one, so one garbled manifest failed runs on healthy landscapes. It now reads only
   the matching manifest.

`pytest -q`: 192 passed, 3 skipped. Five new tests.

## Blockers and open questions

- None for this task.

## Proposals outside scope

- `docs/deploy-handoff.md` and the T-014 brief name `WILDFIRE_WORKER_NAME` and
  `WILDFIRE_WORKER_CLAIM_DELAY_S`; the names match what is implemented. The Compose worker should
  set the delay to 3 and the name to `host-cpu` (ADR-0022).
- The tests use `from conftest import ...` (pytest puts `tests/` on the path). Fine; noted
  because a package-relative import fails.

## Next three actions

1. [claude, api] [WIL-100 T-060] The approximate time scale ADR (a model task, for the maintainer).
2. [claude, api] [WIL-90 T-052] The arrival-time route, due 18 November.
3. [codex] Review this pull request; then T-014 can be merged after it.

## Notes for the next session

- To run the API tests from this worktree with the shared venv: `pip install -e api --no-deps
  --no-build-isolation` points the editable install at the worktree (the migrations are found
  through the package). It was repointed to `WildfireBG-t046` in this session.
- `PG_BIN=C:/Users/Gigabyte/Projects/WildfireBG/api/.venv/postgres/pgsql/bin`, `--basetemp` in the
  scratchpad.
- The worktree has junctions for `api/.venv` and `web/node_modules`, and an ignored `.env`. Remove
  the worktree after the merge.
