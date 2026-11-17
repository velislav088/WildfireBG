# T-056: Start the laptop GPU runner at logon and document it

- **Status:** In progress
- **Owner:** agent:codex
- **Sprint:** 1
- **Depends on:** none
- **Linear issue:** WIL-95
- **Related ADRs:** none
- **Branch:** `ci/T-056-runner-logon`

## Goal

The existing laptop GPU CI runner is online whenever the laptop is on and the
maintainer is logged in, without a manual start.

## Scope

- Current-user logon startup through the existing `start-wildfire-runner.cmd`.
- Runbook start, stop, status and log instructions.
- No second registration, guard changes or credential changes.

## Acceptance criteria

- [ ] After a reboot and logon, the GitHub runner API shows the laptop runner
  online without a manual step.
- [x] Installed guard matches `scripts/ci/gpu_runner_guard.ps1` by SHA-256.
- [x] Runbook has start, stop and check commands and log locations.

## How to test

Follow `docs/runbook.md`, "Laptop runner at logon (Windows)". Inspect the installed
task's trigger, principal and settings; verify a single listener and GitHub online
status. Repeat after an actual reboot/logon before closing this issue.

## Notes for the agent

The 16 November plan authorizes installing startup. Take the shared runner lock.
Never interrupt a running CI job or reboot the shared laptop during agent work.

## Done when

All criteria and `agents/shared/definition-of-done.md` hold. Installation and a
manual task start do not complete the reboot/logon criterion.
