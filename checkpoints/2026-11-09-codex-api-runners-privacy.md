# Checkpoint: API, GPU runners and private readiness

**Privacy: NO-GO.** Do not make the repository private yet. Remaining evidence:
active Pro/Student entitlement and Actions allowance/budget, private app access,
main protection, authenticated homelab access and real GTX 1660 result.

- **Agent:** codex
- **Branch:** `feat/WIL-81-run-idempotency` (final item); separate branches per task
- **PRs:** #106 GPU, #107 bounds API, #108 privacy, #109 runbook, #110 idempotency
- **Ownership:** web/ and docs/report remain Claude's. Coordination is in Linear
  issue comments and PR conversations. No repository settings changed.

## Item status

| Item | Status | Result / owner |
| --- | --- | --- |
| A: paused GPU CI | **done** | #106 merged. Main run 42633937311 succeeded with gpu-sm120 executed, not disabled. |
| B: homelab GTX 1660 | **blocked** | Maintainer: configure the intended existing SSH login/authorized key. Tailnet ping now works; SSH authentication denied. No remote commands, result file or gpu-sm75 runner claimed. |
| C: origin and bounds | **done** | #107 merged, main run 42634682156 green including GPU. ADR-0016 Accepted, NW origin preserved, bounds from Kresna manifest exposed read-only. |
| D: idempotency | **done (implementation)** | #110, ADR-0017, migration, contract and tests complete. Merge only after final checks; merge/main outcomes recorded on WIL-81 and the PR. |
| E: private readiness | **done: NO-GO** | #108 merged; evidence and later tailnet recovery posted on WIL-78. Visibility unchanged. |
| F: runbook | **done** | #109 merged; short guarded homelab setup and existing check-only/full commands documented. Main run 42634998023 green. |

## Evidence and decisions

- A began with no registered runners, missing GPU_RUNNER_ENABLED, and green main
  with GPU skipped. Registered the laptop runner outside git, started it hidden
  from the VS x64 environment, and removed the obsolete gate in the workflow.
  No enable variable/settings mutation. Explicit Python/numpy setup fixes missing
  fixture dependencies; Release/Ninja build targets sm120. GPU job fails on missing
  tests. Cancelled obsolete queued historical main runs to drain the backlog.
- Independent review found workflow conditions alone cannot restrict a malicious
  fork workflow. Installed the reviewed pre-job allowlist outside checkout and
  runner application directories. It accepts only this repo's main pushes. Eight
  allowlist cases pass, and actual main logs confirm guard execution. The runner
  remains online. No runner credentials, tokens or downloaded binaries are in git.
- Local and main GPU tests: 15 passed, one Kresna scenario skipped because rasters
  are absent. This is not a disabled GPU job. Later bounds/privacy/runbook main
  runs also passed with GPU execution.
- C: maintainer delegated M-05 in this session; recorded on WIL-25/WIL-34. The next
  free ADR was 0016. Field is bounds={south,west,north,east}; result path grid.bounds.
  Kresna values: south 41.729160, west 23.055179, north 41.870869, east 23.244562.
  Synthetic fallback transforms all four outer raster corners. Claude has the
  field/PR handoff; WIL-34 remains open for the map acceptance criteria.
- D started only after #107 merged. Global case-sensitive optional key, fixed
  24-hour reservation, normalized request comparison, original run/seed replay,
  409 invalid_request on conflicting payload. Stable enum unchanged. Per-key
  PostgreSQL transaction lock precedes rate lock; run/reservation commit together.
  Repeat submissions do not charge rate allowance or restart failed/completed runs.
  Run `python -m wildfirebg_api.queue` before starting the upgraded API.

## Privacy and access evidence (latest)

Plan omitted by user API; billing-summary 404 requests user scope. Installed-app
enumeration 403 requires a GitHub App token. Linear read/comments and current CLI
read/push work, but private app selection is unproved. Main protected:false.
Ten completed CI runs/all returned attempts total 56 rounded hosted-job minutes,
mean 5.6; 20 runs/day implies 1,568 minutes/14 days or 3,360/30 days. This is a
workload estimate, not account allowance. Browser fallback is unavailable (no
browser host/native pipe), so no signed-in Billing/app evidence could be read.

Tailscale initially reported NoState/no peers and SSH could not resolve homelab.
It recovered later: direct ping succeeds. Normal SSH and tailscale ssh were tried;
existing credentials are denied (publickey,password), so authenticated execution
is still unavailable. No passwords/keys guessed. WIL-80 contains the exact clone,
check-only/full commands and the request to retain gpu-check-sm75-result.md.
WIL-75 was told not to add a benchmark row without that real result. The earlier
privacy report is timestamped before network recovery; latest evidence is here
and in the subsequent WIL-78/WIL-80 comments. NO-GO remains.

## Verification

- Bounds: red tests reproduced missing fields; final API 128 passed / 3 skipped.
- Idempotency: red run 12 failed / 2 passed; final full suite 148 passed / 3 skipped.
  Tests cover identical/conflicting concurrent submissions, expiry/non-extension,
  seed/key normalization, terminal replay, header/CORS validation, rate rollback,
  reservation insertion failure rollback and repeatable migration from 0001.
- Ruff clean; diff checks clean; built wheel includes migrations 0001 and 0002.
- Independent reviews completed for GPU, bounds, privacy/runbook and idempotency.
  Fixed the GPU event boundary and a bounds-doc Unicode regression before merge.
  Clarified normalized payload wording. Existing TestClient deprecation warning
  remains; GPU Kresna data skip and opt-in API integration/platform skips are recorded.
- All PR merges require green checks. PR GPU skips are by design; main GPU must run.

## Next three actions

1. [maintainer] WIL-80: configure authorized homelab SSH or execute the documented
   sm75 check, retain/paste its result; then runner registration can proceed.
2. [claude] WIL-34: consume bounds in the map/overlay and finish the web criteria;
   WIL-75 benchmark row must wait for the real GTX 1660 result.
3. [maintainer] WIL-78: prove entitlement/budget, private app access and protected
   main under the private plan before changing visibility.
