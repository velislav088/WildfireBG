# Checkpoint: GPU guard hardening and session closeout

**Privacy: NO-GO.** Plan/Actions allowance, private app access, main protection and
authenticated homelab access/GTX 1660 result still need maintainer evidence.

- Agent: codex. Branch: `fix/WIL-82-fail-closed-gpu-guard`.
- Prior session details: `2026-11-09-codex-api-runners-privacy.md`.

## Requested items

| Item | Status | Evidence / owner |
| --- | --- | --- |
| A: GPU CI | **done (repair), hardening follow-up gated** | #106 main run 42633937311 passed with GPU. The final hard-abort guard is installed and locally verified; this PR adds its regression to main CI. Merge/main results go on WIL-82/WIL-30. |
| B: GTX 1660/homelab | **blocked** | Maintainer: tailnet ping now succeeds, but existing SSH authentication is denied. No remote command, real result file or gpu-sm75 registration claimed. WIL-80/WIL-75 have attempts and exact commands. |
| C: landscape metadata | **done** | #107, ADR-0016; NW origin preserved; manifest bounds read-only. Main run 42634682156 passed including GPU. Claude owns remaining map criteria on WIL-34. |
| D: idempotency | **done** | #110, ADR-0017, migration 0002. Main run 42637246693 passed including GPU. API148passed/3skipped; wheel includes migration. WIL-81 Done with evidence. |
| E: privacy recheck | **done: NO-GO** | #108; evidence posted on WIL-78, including later network recovery and failed browser fallback. No settings/visibility changes. |
| F: runbook | **done** | #109; short homelab setup/check commands. Main run 42634998023 passed including GPU. This follow-up explains hard-abort semantics. |

## Why a separate hardening task

Reviewing runner v2.338.2 source showed a failed hook is a failed step, and later
`if: always()` steps can still run. The ordinary nonzero guard was insufficient.
The local Worker harness reproduced it: old hook failed, then the helper wrote
its follow-up marker. No fork workflow was executed to test this.

The guard now terminates only the exact installed Worker, confirms exit before
returning, and quarantines/retries when discovery or termination is unavailable.
It handles malformed/missing event files and both PowerShell 7 and the Windows
PowerShell fallback. The default `<runner>/_work/<repository>` layout is required
and confirmed on this machine. The reviewed file is copied outside the checkout
and application directory; installed/source checksums match. Runner remains online.

## Verification

- Red: old guard allowed the follow-up marker after rejection. Expanded red
  cases also reproduced fallback-shell and no-worker discovery failures.
- Green: two unittest methods cover eight event cases and six process cases
  (accept, reject, malformed, unreadable, fallback shell, discovery quarantine).
- The test-created Worker helper models always() continuation; rejection kills
  it or blocks until the test explicitly terminates its disposable process tree.
  The tests never submit a PR job to the real runner.
- Ruff/diff clean. Hosted Linux CI intentionally skips the Windows process case;
  main's Windows GPU job runs it before the CUDA build. GPU PR skip remains by design.
- Independent review confirmed the source finding and reviewed the process boundary.
- No new contract, web/report, repository settings, secrets or data changes.

## Next three actions

1. [maintainer] WIL-80: configure the intended authorized homelab SSH login or run
   check-only/full locally and retain gpu-check-sm75-result.md; then optional
   runner registration and Claude's benchmark row can proceed.
2. [claude] WIL-34: consume bounds in the map/overlay, finish web acceptance.
3. [maintainer] WIL-78: prove entitlement/budget, app private access and protected
   main under the private plan before changing repository visibility.
