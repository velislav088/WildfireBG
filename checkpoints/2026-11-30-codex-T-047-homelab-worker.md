# Checkpoint: 2026-11-30, Codex, T-047 homelab worker

- **Sprint:** 2
- **Branch:** `feat/T-047-homelab-gpu-worker`
- **Issue:** WIL-85

## Done this session

- Added the GTX 1660 systemd user unit, installer, credential template and offline
  tests. The installer builds a Release engine for `sm_75` and uses the deployment
  landscape checker. The unit uses the home-directory CUDA toolkit and the T-024
  worker login. API and deployment contracts are unchanged.
- Added the install, status, boot, update, password rotation and uninstall procedures
  to the runbook. The work remains in the supplied checkout.

## Tests and checks

- `bash -n deploy/worker/install.sh`, Ruff on the new test file and
  `git diff --check` passed. Ruff across `deploy` still reports two existing
  long lines in `landscapes.py` and `validate.py`.
- `pytest deploy` returned 23 passed, 2 skipped and 1 failure. The existing
  backup retention test hit a Windows Git Bash path permission error.
  Six new tests passed, and `systemd-analyze --user verify` was skipped
  because the tool is unavailable in this checkout's Windows environment.
- The synthetic rasters generated and matched the committed manifest locally.
  With PostgreSQL unreachable, the native worker exited with code 1 and a
  psycopg connection error on its first queue operation. The unit uses a
  five-second restart delay and an unlimited start rate.

## Pending acceptance

The Compose stack with PostgreSQL published on the homelab tailnet address is
pending. Live installation, Kresna verification, PostgreSQL login, a public run
reporting the GTX 1660, power-loss requeue and boot recovery without a login
remain unverified.

## Next actions

1. [maintainer] Deploy and migrate the Compose stack, publish PostgreSQL on the
   tailnet address and provision the worker role.
2. [codex] WIL-85 T-047. Install on the homelab, check both statuses, and record
   a public result with the GTX 1660 device string and a run ID.
3. [maintainer and codex] WIL-85 T-047. Run the power-loss and unattended reboot
   checks and record the outcomes.
