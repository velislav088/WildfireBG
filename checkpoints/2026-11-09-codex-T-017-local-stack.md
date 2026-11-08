# Checkpoint: 2026-11-09, codex, T-017 local demo stack

- **Agent:** codex
- **Session length:** about 35 minutes
- **Sprint:** 0
- **Branch(es):** `feat/T-017-local-stack`
- **PR(s):** pending creation; linked from WIL-21

## Done this session

- WIL-21 / T-017 implements PowerShell and Linux shell entry points around one
  owned local-stack runner: PostgreSQL 16, migrations, API, worker and Vite.
- Documented the clean-checkout prerequisites, start/status/stop/reset commands,
  keep-data behavior and diagnostics in `docs/runbook.md`.
- Docker Desktop's client is installed but its daemon is unavailable; selected
  portable PostgreSQL 16.6. No existing database is adopted.
- Independent review found orphan-child cleanup and disappearing startup logs;
  regression tests failed before the fixes and passed afterward. Cleanup now
  recovers marked children and scrubbed engine children by owned output paths,
  while startup errors retain redacted diagnostic tails after cleanup.

## Decisions made or changed

- None. The issue already permits portable/native PostgreSQL when Docker cannot run.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- API `ruff check .`, `pytest -q`: 62 passed, 3 skipped on Windows. Skips are
  opt-in real-engine integration, unavailable symlink privilege and native Linux
  shell test. The local runner contributes 15 passing tests; no engine/GPU is
  required for unit tests. `ruff check scripts/dev` passes.
- `bash -n scripts/dev/demo.sh` passes using Git Bash. Full Linux-stack execution
  was not verified; Linux shell/runner tests also run in the existing API CI job.
- AC 1: cloned the branch into `C:/Users/Gigabyte/Projects/WildfireBG clean demo`,
  including spaces in its path. Followed only the runbook: new venv, API dev
  dependencies, npm ci and CPU CMake build. With documented PG_BIN/alternate ports,
  `demo.ps1 start` started all four services and the browser loaded the application.
- AC 2: clean-clone GET `/v1/health` returned status ok, database ok, engine 0.2.0.
  GET `/v1/landscapes` reported synthetic-01, 512x512, 30 m cells.
- AC 3: isolated Chromium clicked the map, set wind 6 m/s toward 225 degrees and
  submitted 500 members, max_steps 400. Run
  `run_5f8cb61e4d5d440b88f3bce7f7b6f191` succeeded on CPU in 6334 ms;
  the 1,048,862-byte GeoTIFF rendered a 512-pixel overlay. Engine 0.2.0 was built
  from the clean clone at pre-rebase commit 9310588. No browser errors. Inspected
  desktop and 360-pixel mobile screenshots; no horizontal overflow.
- AC 4: tests `test_missing_engine_has_clear_error`,
  `test_port_in_use_has_clear_error` and
  `test_database_unreachable_is_clear_and_does_not_print_credentials` pass.
- AC 5: actual owned-process tests, PID-reuse protection, unmarked-directory and
  orphan-child tests pass. Windows stack stop -KeepData preserved PostgreSQL and
  a succeeded run across restart; reset removed owned runtime data and recorded
  process IDs. The original development-stack test also verified this lifecycle.
- AC 6: local checks pass; PR CI and merge verification follow. Main CI completion
  is currently blocked by its unrelated queued GPU job (WIL-63).
- No product strings, API errors or contracts changed. New sources include SPDX.

## Blockers and open questions

- Main run 42532599897 (c62eb303) has successful repository, API, web and engine
  jobs, but GPU is queued on self-hosted/gpu-sm120. WIL-30 runner registration is
  Todo. WIL-21 must remain In Review after merge until main CI completes green.

## Proposals outside scope

- WIL-63 (Backlog): prevent indefinite main CI queues when the GPU runner is
  unavailable. Preserve GPU checks when enabled; do not waive actual failures.

## Next three actions

1. [codex] WIL-21 T-017: open the template REST PR, verify green PR CI and merge;
   mark Done only after main CI is green. Move the brief after merge.
2. [maintainer] WIL-30 M-03 / WIL-63: provide the GPU runner or schedule an explicit
   availability gate so main CI can finish.
3. [codex] WIL-29 T-019: next unblocked Todo by priority then due date; T-006 and
   T-005b are Done. Add engine-device selection and the approved optional fields.

## Notes for the next session

- The launcher tests use private API 18000, web 15173, PostgreSQL 15433 to avoid
  disturbing the existing prototype on 8000/5173. Local .env is never committed.
- Browser evidence is ignored under `api/.venv/browser-qa/t017-*`. The clean clone
  uses its own compiled engine and generated seed-7 512x512 landscape.
- On this Windows account pytest's default temporary ACLs are unsuitable; use an
  ignored `.venv` basetemp and cache directory when running local tests.
