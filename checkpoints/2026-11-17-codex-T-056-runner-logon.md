# Checkpoint: 2026-11-17, codex, runner logon startup

- **Agent:** codex
- **Session length:** ongoing sprint session
- **Sprint:** 1
- **Branch(es):** `ci/T-056-runner-logon`
- **PR(s):** opened from this branch for T-056

## Done this session

- Saved and printed the parallel session prompt outside the repository.
- Read current main, open-branch checkpoints, shared rules, roles, plan and
  ADR-0025 acceptance. Re-reviewed the integration of #134: unchanged web tree
  relative to the previously reviewed head, applicable hosted checks green.
  Posted a COMMENT review and sync handoff. Claude Code subsequently merged it.
- Installed the current-user `WildfireBG GPU runner` scheduled task under the
  runner lock. It calls the existing helper at logon, hidden, with an interactive
  limited token, no credentials, unlimited duration, battery stops disabled,
  overlapping starts ignored and three one-minute failure retries.
- Handed the idle listener over to the task. Its old broker session caused a
  transient conflict, then the new listener reconnected at 07:57:12 UTC.
- Documented installation, start, stop, status, logs, disable/removal and guard
  comparison in the runbook. Restored the missing brief from the live issue.

## Decisions made or changed

- None. Startup is authorized in the 16 November plan and this session prompt.

## Contracts touched

- `docs/engine-interface.md`: none.
- `docs/api.md`: none.
- `config/spread_model.yaml`: none.

## Tests and checks

- Scheduled task exports confirm the intended trigger, principal and settings.
- Exactly one listener after launch; another Start-ScheduledTask preserves its PID.
- Helper log says Listening for Jobs; GitHub reports online and idle.
- Installed and repository guard SHA-256 both
  `FA06BEFBE041C36A806F58333BB4557B58CDAE4A08D0D9B0816DFDF14566C074`.
- API pre-push checks: Ruff passes; 25 files formatted; pytest 213 passed,
  3 skipped in 133.90 seconds, one existing Starlette/httpx deprecation warning.
  PG_BIN set to existing PostgreSQL binaries; PYTHONPATH and basetemp point
  inside this worktree. Shared environment was used read-only, never repointed.
- `git diff --check` passes. No product source, guard or credential changed.

## Blockers and open questions

- Actual reboot/logon acceptance remains open. The exact next-restart check is
  posted once on T-056. Do not mark the task Done from a manual task launch.
- T-014 formally waits for T-062; requested the remaining #133/#135 reviews.
- Posted the concrete T-063 token variable/file handoff, without its value.

## Proposals outside scope

- None.

## Next three actions

1. [claude] Review this T-056 documentation PR; maintainer verifies next real logon.
2. [codex] WIL-39 T-014: resume when T-062 clears, rebase and deploy on the tailnet.
3. [codex] WIL-106 T-064: record manager acceptance and implement ADR-0025.

## Notes for the next session

- Runner lock released after the task connected. The installed task remains running.
- Local task XML and working plan are in the external sync folder, not in git.
- Partial issue must remain In Progress until reboot/logon evidence exists,
  even if its documentation PR merges. Do not move its active brief to done yet.
