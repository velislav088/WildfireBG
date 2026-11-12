# Checkpoint: 2026-11-12, claude, T-045 run outputs in PostgreSQL

- **Agent:** claude (lane takeover in `api/`, at the maintainer's request on 12 November)
- **Session length:** part of the planning session of 12 November
- **Sprint:** 1
- **Branch(es):** `feat/T-045-run-outputs-in-postgresql`
- **PR(s):** the pull request that carries this file. Not merged. **Codex reviews it first.**

## Done this session

- Migration `0003_run_outputs.sql`: `run_outputs(run_id, name, content bytea, stored_at)`, primary
  key `(run_id, name)`, cascading foreign key to `runs`. `Queue.migrate()` applies it.
- `Queue.finish(run, error, outputs)`: the state change keeps its lease condition, and the output
  rows are inserted in the same transaction, only when the update matched and the run succeeded.
  `Queue.output` reads one file. `Queue.expire_outputs` moves old succeeded runs to `expired` and
  deletes their outputs in one statement.
- Worker: reads the fixed allowlist `OUTPUT_NAMES` from its attempt directory; a missing file or
  one above `WILDFIRE_MAX_OUTPUT_BYTES` fails the run with `engine_error`; sweeps retention at most
  every ten minutes; deletes the attempt directory after the outcome is recorded unless
  `WILDFIRE_KEEP_RUN_FILES=1`.
- Service and routes: both download routes and the `device` field read the stored rows. A
  succeeded run without a stored output answers `503 service_unavailable`. The API no longer reads
  `WILDFIRE_RUNS_DIR`.
- `docs/api.md`: the two edits of ADR-0019 section 6, copied from the ADR. `api/README.md` and
  `.env.example`: the three new variables and a section "Run outputs".

## Decisions made or changed

- None. One reading of the brief, for the reviewer: "the worker removes its local attempt
  directory" is taken literally. The request file and the private engine log, which the adapter
  writes beside that directory, are kept, because the runbook relies on the log to investigate
  CUDA failures. They are small. Say so in the review if they should go as well.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: the two wording edits approved by ADR-0019 section 6, and nothing else
- `config/spread_model.yaml`: none

## Tests and checks

- `ruff check .` and `ruff format --check .`: clean.
- `pytest -q` in `api/`: 166 passed, 3 skipped (148 passed before). New file
  `api/tests/test_run_outputs.py`, 18 tests; two tests in `test_device_policy.py` now change the
  stored manifest instead of a file on disk.
- Real engine, opt-in test (`-m engine`, `WILDFIRE_ENGINE_BIN` set): 1 passed. A real TIFF was
  stored and served.
- Local stack on the laptop (`scripts/dev/demo.ps1 start`, CUDA build, `WILDFIRE_ENGINE_DEVICE=auto`):
  run `run_837beff5001e450db11f2a5dfbe6ce75` on `synthetic-01` succeeded on
  `cuda:NVIDIA GeForce RTX 5050 Laptop GPU`. The TIFF (1,048,862 bytes, `image/tiff`) and the
  manifest (`application/json`) came back from the API. On the worker disk only the request file
  and the engine log were left for that run.
- **Not done:** the brief asks for the end-to-end run "in the browser". It was done over HTTP with
  a script, not in the browser. No route, payload or media type changed, and the contract test
  passes, but nobody has looked at the overlay in the web app with this branch.
- The Kresna tile was not in this worktree, so the stack listed `synthetic-01` only.

## Which test proves which criterion

| Criterion | Test |
|-----------|------|
| Migration, additive, applies twice | `test_migration_creates_run_outputs_and_applies_twice` |
| Outputs and state in one transaction; lost lease stores nothing | `test_worker_stores_the_allowlisted_outputs_with_the_state_change`, `test_lost_lease_stores_nothing`, `test_stale_worker_cannot_overwrite_another_workers_result` |
| File above the limit fails the run | `test_output_larger_than_the_limit_fails_the_run` |
| Routes return the stored bytes, same media types, `device` from the stored manifest | `test_routes_return_the_stored_bytes_unchanged` |
| Succeeded run without output answers 503 | `test_succeeded_run_without_stored_output_is_unavailable` |
| Retention, one statement, at most every ten minutes, 409 afterwards | `test_retention_expires_old_runs_and_deletes_their_outputs`, `test_worker_sweeps_retention_at_most_every_ten_minutes` |
| Attempt directory removed unless told to keep it | `test_worker_removes_its_attempt_directory_unless_told_to_keep_it`, `test_failed_attempt_directory_is_removed_too` |
| API serves a result with an empty runs directory | `test_api_serves_results_without_the_runs_directory` |
| Contract | `tests/test_contract.py` (unchanged, passes) |

## Blockers and open questions

- Codex's review. This is `api/` code written outside its owner's lane.
- A database that already has succeeded runs loses their downloads (ADR-0019, consequences). The
  local demo database is recreated on `reset`, so nothing needs doing there.

## Proposals outside scope

- `scripts/dev/local_stack.py` still passes `WILDFIRE_RUNS_DIR` to the API process. It is harmless
  now and can be dropped by its owner.

## Next three actions

1. [codex] [WIL-83 T-045] Review this pull request, then start [WIL-39 T-014].
2. [claude] [WIL-84 T-046] Queue rules for remote workers, on top of this branch once it is merged.
3. [claude] [WIL-90 T-052] Arrival-time API. `OUTPUT_NAMES` in `worker.py` is the allowlist to extend.

## Notes for the next session

- T-046 changes `Queue.claim`, `Queue.requeue_expired` and `Worker.once` in the same files. Branch
  from `main` after this is merged, or from this branch if it is still open.
- To run the API tests on the laptop: `PG_BIN=<Projects>/WildfireBG/api/.venv/postgres/pgsql/bin`
  and `--basetemp` pointing at a writable directory, because the default pytest temp directory is
  not writable in an agent session.
