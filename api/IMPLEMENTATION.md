# T-002 implementation plan

Goal: implement contract v1 with a PostgreSQL queue and a fake engine in tests.
Architecture: thin FastAPI routes use a service, landscape reader, queue, and injected
engine adapter. Python 3.12+, FastAPI, Pydantic v2, psycopg, pytest, rasterio, pyproj.
Spec: agents/tasks/active/T-002-job-api-skeleton.md.

## Constraints and ruling

- Only api/ product changes; no engine, config, or contract edits.
- Stable HTTP error codes, strict request fields, server seeds, SPDX headers.
- Ruling: exit 3 maps to engine_error, following the maintainer's delegation to
  resolve the mismatch without adding an HTTP code; engine-interface.md still
  names landscape_error. Revisit once the maintainer reconciles the contracts.
- FakeEngine is test-only. Production has a documented unavailable adapter until T-006.

## Steps

1. Write route, error, seed, spatial validation and contract tests; run them red.
   Implement models.py, landscapes.py, service.py and main.py; run green.
2. Write PostgreSQL claim/lease and worker tests; run red. Implement queue.py,
   migrations/0001_init.sql, engine.py, worker.py and test FakeEngine; run green.
   Real queue tests use PostgreSQL, never an emulated lock or fake SQL executor.
3. Verify malformed ids, file readiness/traversal, nonfinite inputs, stale worker
   completion, concurrent claims and rate-limit boundaries with behavior tests.
4. Document environment, migration and worker instructions in README.md; run
   ruff check . and pytest -q, review the diff, and attach criterion/test mapping
   to the checkpoint and template PR. Merge only with green CI.

## Progress

- 38 tests pass on PostgreSQL 16.6; ruff check passes. Initial missing-package
  test run was red before implementation. Review regressions for UTC and malformed
  metadata failed before fixes and now pass. Built wheel contains migration SQL.
- Independent review: lease fencing, atomic claims and file boundaries sound.
  Fixed UTC session setting, stable malformed-manifest errors and wheel resource
  packaging. No deferred minor findings.
