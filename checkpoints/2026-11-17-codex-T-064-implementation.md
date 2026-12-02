# Checkpoint: 2026-11-17, codex, cluster telemetry implementation

- **Agent:** codex
- **Session length:** ongoing sprint session
- **Sprint:** 1
- **Branch(es):** `feat/T-064-cluster-api`
- **PR(s):** #143, implementation added to the accepted proposal

## Done this session

- Recorded the manager's exact Status/Deciders/index wording from the acceptance
  at c09d539. Applied both approved blocks to `docs/api.md` verbatim.
- Added migration 0005, public registry with per-process identity, heartbeat
  ownership and stale takeover, public labels captured at claim, and fenced
  engine summaries retained after output expiry. Legacy backfill is idempotent.
- Added workers/stats routes and allowlisted models, five-second caches, queue
  position and terminal elapsed timings. Internal worker identity stays private.
- Added a separate always-on presence thread through idle and blocking execution.
- Added mocked cluster routes/metadata and a browser route test for consumers.
- Inspected real engine manifest construction: it has no host topology, scratch
  paths or database credentials. Existing artifact serving remains unchanged;
  arbitrary private diagnostics must not be added to this public engine artifact.
- Reviewed #148 for Claude Code, with one P2 wording correction and its explicit
  GPU-time acceptance gap. Seven focused data tests pass. Posted the review on
  GitHub and Linear, and logged the handoff. No changes in Claude's source.

## Decisions made or changed

- No new ADR. Implemented ADR-0025 accepted by the manager, never self-accepted.

## Contracts touched

- `docs/api.md`: the two accepted ADR-0025 blocks, verbatim checked.
- `docs/engine-interface.md`: none.
- `config/spread_model.yaml`: none.

## Tests and checks

- Initial 21 telemetry tests failed on the missing behavior, then passed.
- Expanded tests exercise freshness, idle/busy/offline, label collisions,
  duplicate internal names, replacement instance fencing, retries, queue ties,
  legacy metrics, medians, device shares, rename history, retention and timing.
- Privacy sentinels cover metadata, workers, stats, result, manifest, health and
  errors; connection diagnostics stay out of 503 responses.
- Blocking engine-call test proves the independent presence thread continues.
- Two additional red/green regressions preserve the last verified device when
  a later manifest lacks it and reject overflowing runtime metrics safely.
- Updated an old no-worker-field assertion to the accepted public-null contract.
  Corrected a misplaced new test assertion; the earlier full run's two failures
  were addressed before the successful full run.
- Final API checks: Ruff/format pass; 240 passed, 3 skipped in 120.46 seconds,
  one existing Starlette/httpx warning. Dedicated editable venv in this worktree;
  PG_BIN set, basetemp inside the worktree. Shared install never repointed.
- Browser route test failed on absent mock routes, then full Playwright passed:
  59 Chromium tests in 38.9 seconds, under the e2e lock. Lock released afterward.
  Web typecheck and lint pass. Mocked browser checks are not a two-machine demo.
- Both exact contract blocks independently match the accepted ADR source.

## Blockers and open questions

- Two-machine evidence remains incomplete. Tailscale reports NoState and the
  documented home-server name does not resolve. Exact reconnect step posted on
  M-19 without changing its completed state. No host changes or workaround ports.
- Claude Code implementation review and final-head CI remain required. Keep the
  PR draft and issue open until actual evidence and review are complete.
- T-014 still formally waits for T-062; requested its remaining #133/#135 reviews.

## Proposals outside scope

- npm ci reports 10 advisories (8 moderate, 2 critical) in unchanged web dependency
  lockfile. Dependency/security triage belongs to the queued tasks; no blind fix.

## Next three actions

1. [claude] WIL-106 T-064: review #143 implementation at its new head.
2. [maintainer/codex] WIL-106 T-064: restore tailnet access and prove two machines,
   verified devices and offline transition before completion.
3. [codex] WIL-39 T-014: return when T-062 clears; otherwise continue queue blockers
   and prepare the settlements ADR for WIL-107 T-066.

## Notes for the next session

- This branch has been rebased onto current main; push with an exact old-head
  lease because the earlier proposal history was rewritten on this owned branch.
- No GPU benchmark was started; nvidia-smi sees the laptop GPU now. Claude was
  informed on #148 for its outstanding GPU experiment.
