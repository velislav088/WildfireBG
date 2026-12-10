# A1, part 1: the rollout fence — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Before the 0.4 model ships, make it impossible for a worker to compute a run that was
accepted for a different model version, and make sure no run waits in the queue for ever.

**Architecture:**
- **Pinning:** every new run stores the `model_version` of the config the API was using. A worker
  states its own model version inside the claim transaction (`set_config`, local to the
  transaction).
- **The fence:** a PostgreSQL trigger refuses the `queued → running` change unless the two match.
  Old worker code never states a version, so the database refuses its claims, whatever code it runs.
- **Presence:** every worker heartbeats its model version into a small presence table, so the API
  can refuse a run that no live worker could take. A deadline fails runs left unclaimed for 30
  minutes.

**Tech Stack:** Python 3.12, psycopg 3, PostgreSQL 16, FastAPI, pytest.

**Spec:** `docs/decisions/ADR-0029-real-time-and-wind-series.md`, "Compatibility and rollout", steps
1 to 4. Linear WIL-154 (A1).

**Later parts of A1, separate plans:**
- part 2: the engine contract (config schema 2, manifest fields, horizons, 50,000 steps);
- part 3: the calibration sweep and `calibration.md`;
- part 4: API and web time, `horizon_min`, and GPU-only long runs.

## Changed after review

The first Codex review of PR #210 changed four decisions below; the code and tests follow this list.

- **Symmetric fence.** A worker that declares a version starts only runs pinned to it; a worker
  that declares nothing starts only unpinned runs. Trigger: `NEW.model_version IS DISTINCT FROM
  NULLIF(current_setting('wildfire.worker_model_version', true), '')` raises `WF001`. Claim filter:
  `model_version IS NOT DISTINCT FROM %s`.
- **Live legacy runs are pinned once.** When migration 0007 adds the column, it sets
  `model_version = '0.3-provisional'` on runs that are `queued` or `running`, the only model that
  existed then. This matches the ADR, so the PR no longer deviates from it.
- **Landscapes in presence.** `worker_models` has `landscapes text[]` (NULL: any).
  `report_model(instance_id, model_version, landscapes=None)` and
  `capable_worker_seen(model_version, landscape_id=None, within_s=45)`. The admission check runs
  after landscape validation, so an unknown landscape is still a 404.
- **The API alone applies the deadline**, on each submission and on a status request for a queued
  run. Workers no longer call `fail_stale_queued`, so the setting lives in one place. A worker that
  returns after 30 minutes may still claim a run the API has not yet failed, and then computes it.

The second review added:

- **One config per worker process.** `build_worker` copies the engine config into `runs_dir` once
  (`snapshot_engine_config`, named by its SHA-256). The worker declares that copy's model and the
  engine runs with it, so a `git pull` under a running native worker changes nothing until a restart.
- **Only the claim path refreshes the landscape list.** The worker scans once at start; the heartbeat
  reports the last list it found.
- **A status poll always re-reads a queued run** after applying the deadline, so a concurrent poll
  that failed it is seen.
- `deploy/check_stack.py` retries a 503 on its submission for up to 90 s while the first worker
  reports.

## Global Constraints

- Migrations are additive only; new file `api/migrations/0007_model_fence.sql`, idempotent like
  0006 (safe to run twice), appended to the list in `Queue.migrate`.
- No new API error code. Use `service_unavailable` (HTTP 503, `Retry-After: 60`) at submission, and
  as the run's error code for the queue deadline.
- Runs created before the migration have `model_version` NULL. (Superseded after review: see
  "Changed after review" below.)
- Logs never contain request bodies, seeds or connection strings (existing rule in `worker.py`).
- Commit subjects: `type(scope): lowercase text`, at most 72 characters, no period, no AI attribution.
- Tests run with `PG_BIN` set to a PostgreSQL 16 `bin` folder and `--basetemp` in a scratch folder.
  In a worktree, install the API editable from that worktree first: a shared virtual environment
  loads the migrations of whichever checkout it was installed from.

## Review Focus

1. **An old worker (no declared version) races a new one for a pinned run.** It must get a database
   error, and the run must stay `queued` for the new worker. Test:
   `test_claim_without_declared_version_is_refused`.
2. **A run for another model at the head of the queue** must not block a matching run behind it: the
   filter goes before `LIMIT 1`. Test: `test_claim_skips_runs_for_other_models`.
3. **A requeued run** (lease expired) keeps its `model_version`, and its deadline restarts from
   `queued_at`. Test: `test_deadline_counts_from_requeue`.
4. **API tests and the local demo with no worker running.** The admission check is a setting
   (`WILDFIRE_REQUIRE_CAPABLE_WORKER`). Test settings turn it off, and production keeps it on.
   Test: `test_submit_refused_when_no_capable_worker`.
5. **A worker whose config has no `model_version`** must fail at start with a clear message, not
   claim runs. Test: `test_read_model_version_rejects_missing`.

---

### Task 1: Read the model version from the config

**Files:**
- Create: `api/wildfirebg_api/model_version.py`
- Test: `api/tests/test_model_fence.py`

**Interfaces:**
- Produces: `read_model_version(config: Path) -> str`. Raises `ValueError("model_version missing in <file name>")` when the key is absent, empty or not a string.

- [ ] **Step 1: Write the failing tests** `test_read_model_version_returns_value` (a YAML file with
  `model_version: "0.3-provisional"` gives `"0.3-provisional"`), `test_read_model_version_rejects_missing`
  (no key, `model_version: ""` and `model_version: 3` each raise `ValueError`), and
  `test_repository_config_has_model_version` (the repository's `config/spread_model.yaml` gives a
  non-empty string).
- [ ] **Step 2:** Run `pytest tests/test_model_fence.py -v`. Expected: FAIL (module missing).
- [ ] **Step 3:** Implement it with `yaml.safe_load`. Only the file name goes into the message,
  never the full path.
- [ ] **Step 4:** Run again. Expected: PASS.
- [ ] **Step 5:** Commit `feat(api): read the model version from the engine config`.

### Task 2: Migration and the database fence

**Files:**
- Create: `api/migrations/0007_model_fence.sql`
- Modify: `api/wildfirebg_api/queue.py` (`migrate` list, `submit`, `claim`)
- Test: `api/tests/test_model_fence.py`

**Interfaces:**
- Produces:
  - **Column:** `runs.model_version text NULL`.
  - **Table:** `worker_models(instance_id text PRIMARY KEY, model_version text NOT NULL, last_seen_at timestamptz NOT NULL)`.
  - **Trigger:** function `runs_claim_fence()`, trigger `runs_claim_fence` (`BEFORE UPDATE ON runs FOR EACH ROW WHEN (OLD.state = 'queued' AND NEW.state = 'running')`). It raises with SQLSTATE `WF001` and the message `worker model version does not match the run` when `NEW.model_version IS NOT NULL` and `current_setting('wildfire.worker_model_version', true)` is NULL, empty, or different from `NEW.model_version`.
  - **`Queue.submit`:** new keyword argument `model_version: str | None = None`, stored on the row.
  - **`Queue.claim`:** new keyword argument `model_version: str | None = None`. When given, it runs `SELECT set_config('wildfire.worker_model_version', %s, true)` first in the same transaction, and the inner `SELECT` adds `AND (model_version IS NULL OR model_version = %s)` before `ORDER BY … LIMIT 1`. When None, the claim may take only NULL-version runs: same filter with `model_version IS NULL`.

- [ ] **Step 1: Write the failing tests** (use the `queue` fixture):
  - `test_claim_by_matching_worker`: `submit(..., model_version="m1")`, then `claim(model_version="m1")` returns that run, with `state == "running"`.
  - `test_claim_skips_runs_for_other_models`: an older run for `"m0"` and a newer one for `"m1"`. `claim(model_version="m1")` returns the newer one, and the older one stays `queued`.
  - `test_claim_without_declared_version_is_refused`: a raw `UPDATE runs SET state='running' WHERE id=%s` on an `"m1"` run, on a fresh connection, raises `psycopg.errors.RaiseException` (or the class for SQLSTATE `WF001`), and the run stays `queued`.
  - `test_legacy_run_claimable_by_any_worker`: a run submitted without `model_version` is returned by `claim(model_version="m1")` and by `claim()`.
  - `test_migration_runs_twice`: calling `queue.migrate()` again raises nothing.
- [ ] **Step 2:** Run them. Expected: FAIL.
- [ ] **Step 3:** Write `0007_model_fence.sql`:
  - `ADD COLUMN IF NOT EXISTS` for the column;
  - `CREATE TABLE IF NOT EXISTS` for the presence table;
  - `CREATE OR REPLACE FUNCTION` for the trigger function, in PL/pgSQL;
  - `DROP TRIGGER IF EXISTS` followed by `CREATE TRIGGER`.

  Then change `submit` and `claim` as in Interfaces.
- [ ] **Step 4:** Run the new tests and the whole suite (`pytest -q`). Expected: all pass. Existing
  tests pass no version, so their runs are legacy runs.
- [ ] **Step 5:** Commit `feat(api): fence claims by model version in the database`.

### Task 3: Worker presence, admission check and queue deadline

**Files:**
- Modify: `api/wildfirebg_api/queue.py`, `api/wildfirebg_api/worker.py`, `api/wildfirebg_api/service.py`, `api/wildfirebg_api/settings.py`, `api/tests/conftest.py`
- Test: `api/tests/test_model_fence.py`

**Interfaces:**
- Consumes: `read_model_version` (Task 1); `Queue.submit` and `Queue.claim` with `model_version` (Task 2).
- Produces:
  - `Queue.report_model(instance_id: str, model_version: str) -> None`: an upsert into `worker_models` with `last_seen_at = clock_timestamp()`. The same statement deletes rows older than one day.
  - `Queue.capable_worker_seen(model_version: str, within_s: float = 45) -> bool`.
  - `Queue.fail_stale_queued(deadline_s: float) -> int`: queued runs with `queued_at <= now − deadline_s` become `failed`, with `finished_at` set and error `{code: service_unavailable, message: "No worker could take this run"}`. Each is logged as `run_unclaimed` with its id only.
  - **Settings:**
    - `queued_deadline_s` (env `WILDFIRE_QUEUED_DEADLINE_S`, default `1800`, finite and > 0);
    - `require_capable_worker` (env `WILDFIRE_REQUIRE_CAPABLE_WORKER`, default `true`; accepts `true`/`false`/`1`/`0`).
  - **Worker:**
    - reads `self.model_version = read_model_version(settings.engine_config)` in `__init__`;
    - calls `report_model` in `announce()`, before the public-name check, so unnamed workers report too;
    - passes `model_version` to `claim`;
    - calls `fail_stale_queued(settings.queued_deadline_s)` in `once()`, next to `requeue_expired`.
  - **Service:**
    - reads the model version once at start;
    - in `submit`, after the replay check: `fail_stale_queued`, then raises
      `DomainError(service_unavailable, 503, "No worker can take this run", retry_after=60)` when
      `require_capable_worker` is on and `capable_worker_seen(model_version)` is false;
    - passes `model_version` to `Queue.submit`.

- [ ] **Step 1: Write the failing tests:**
  - `test_report_model_and_capable_worker_seen`: after `report_model("i1", "m1")`, `capable_worker_seen("m1")` is true and `capable_worker_seen("m2")` is false. With `within_s=0`, the result is false.
  - `test_fail_stale_queued_fails_old_runs_only`: set one run's `queued_at` 31 minutes back with raw SQL, and leave another fresh. `fail_stale_queued(1800)` returns 1; the old run is `failed` with code `service_unavailable`, and the fresh one stays `queued`.
  - `test_deadline_counts_from_requeue`: a run created 40 minutes ago but requeued (`queued_at`) 1 minute ago is not failed.
  - `test_submit_refused_when_no_capable_worker`: an app built with `require_capable_worker=True` and no presence row. `POST /v1/runs` gives 503, code `service_unavailable` and `Retry-After: 60`. After `report_model` with the config's version, the same POST gives 202.
  - `test_worker_claims_with_its_model_version`: a `Worker` built over a config with `model_version: m1` (see `test_worker_role.py` for how workers are built in tests) claims an `"m1"` run, and leaves an `"m0"` run alone.
  - In `conftest.py`'s `setup` fixture, pass `require_capable_worker=False`.
- [ ] **Step 2:** Run them. Expected: FAIL.
- [ ] **Step 3:** Implement the Interfaces.
- [ ] **Step 4:** Run `ruff check . && ruff format --check . && pytest -q` in `api/`. Expected: clean, all pass.
- [ ] **Step 5:** Commit `feat(api): admit runs only for a live worker of the same model`.

### Task 4: Documents and deployment settings

**Files:**
- Modify: `docs/api.md`, `docs/deployment-operations.md`, `deploy/.env.example`, `deploy/docker-compose.yml` (only if it lists worker env vars explicitly)

- [ ] **Step 1: Document the behaviour:**
  - `docs/api.md`, under `POST /v1/runs`: the new 503 when no live worker can take the run, and that
    a queued run unclaimed for 30 minutes fails with `service_unavailable`.
  - `docs/deployment-operations.md`: the two settings, and the rollout order from ADR-0029: update
    every worker before shipping a new model version. Also how to see each worker's model, with
    `SELECT * FROM worker_models`.
- [ ] **Step 2:** Add both settings, commented, to `deploy/.env.example`.
- [ ] **Step 3:** Run the repository checks that cover docs: `bash scripts/check_spdx.sh` (or the CI
  job's command) and `python scripts/ci/check_private_data.py`. Expected: clean.
- [ ] **Step 4:** Commit `docs(api): document the model fence and the queue deadline`.

### Task 5: Pull request and review

- [ ] Push the branch `feat/WIL-154-model-fence` and open a PR. The body has no Linear ids of open
  issues, per the maintainer's rule. Codex reviews it with `codex exec -s read-only`; post the
  findings and answers on the PR. Merge on green checks plus that review, then restore any Linear
  state that the integration changed.
