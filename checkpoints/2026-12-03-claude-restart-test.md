# Checkpoint: 2026-12-03, claude, restart and power-cut test results

- **Agent:** claude
- **Branch(es):** `docs/T-092-restart-test`
- **PR(s):** opened this session

## Done this session

- Recorded the restart tests measured on 3 December 2026 (M-26, Linear WIL-135) in `docs/benchmarks/restart.md`: PostgreSQL crash recovery under a running run, GPU worker SIGKILL, database outage before and after PR #192, and a real reboot of the homelab (containers healthy in about 24 s, all three workers online, smoke test passed).
- Updated `docs/runbook.md`, `docs/presentation/qa.bg.md` (question 28 and the check list), `docs/submission/readiness.md` and the evidence table in `docs/testing.md`.

## Decisions made or changed

- none

## Contracts touched

- none

## Blockers and open questions

- Not tested: a real power cut with a run in flight; a reboot of the laptop and its logon task.
