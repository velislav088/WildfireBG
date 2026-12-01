# Checkpoint: 2026-11-30, Codex, T-024 laptop worker

- **Branch:** `feat/T-024-laptop-gpu-worker`
- **Issue:** WIL-49

## Done this session

- Added the PostgreSQL worker login and Windows launcher, with setup and rotation in the runbook.
  Heartbeat, lease and worker name live on `runs` in this checkout. The retention DELETE needs
  column-level SELECT on `run_outputs.run_id`. The worker uses no registry, sequence or custom
  function. Application behavior, contracts and CI workflow are unchanged.
- The API pytest job discovers the new integration test. It uses the existing test PostgreSQL
  fixture and `psql` to apply the role twice in a scratch database on a disposable cluster.

## Tests and checks

- Ruff lint and formatting, Windows PowerShell 5.1 parsing, deployment Bash syntax and
  `git diff --check` passed. The targeted pytest run returned 23 passed and 3 skipped,
  including the role test skip. The launcher tests covered quoted settings, redacted errors
  and rejection of a damaged raster.
- Windows PowerShell 5.1 `status` and `stop` worked with a disposable process and log.
  `status` reported an unreachable queue for the placeholder endpoint. A second start reused
  the saved process check. `start -WhatIf` refused the missing config and the missing
  engine in separate runs. The GPU was visible to `nvidia-smi`.
- The full API suite returned 42 passed, 4 skipped and 177 setup errors from the existing
  PostgreSQL fixture. There was no `WILDFIRE_TEST_DATABASE_URL` or local PostgreSQL tooling,
  and Docker's daemon was unreachable. The deployment suite returned 17 passed, 1 skipped
  and 1 existing Windows Git Bash backup test failure from sandbox path permissions.
- The sandbox rejected cleanup of ignored verification scratch under `runs/` and
  `api/.venv/`. The temporary worker configuration and smoke log were removed.

## Pending acceptance

The home-server stack has yet to be deployed. Live role grants and the real CUDA
launcher session, public RTX 5050 and CPU run IDs, Wi-Fi loss requeue and attempt-limit
timings, and a GPU CI run while the laptop worker is idle are unverified. GitHub's runner
status request was blocked by the local network sandbox.

## Next actions

1. [maintainer] Deploy the stack and provision the worker role. Run the role test on a
   disposable PostgreSQL cluster.
2. [codex] Record the public GPU and CPU runs, Wi-Fi loss recovery and idle-worker GPU CI result.
3. [codex] Continue with T-047, the home-server GTX 1660 worker, after acceptance.
