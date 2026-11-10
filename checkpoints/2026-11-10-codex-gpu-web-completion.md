# Checkpoint: 2026-11-10, codex, GPU and web completion

- **Agent:** codex
- **Sprint:** 1
- **Branches:** `feat/T-051-arrival-time-output`, `fix/T-018-review-handoff`,
  `fix/T-048-review-handoff`, `docs/T-051-T-018-T-048-completion`
- **PRs:** #120, #116 and #117 merged; this checkpoint archives their completed briefs.

## Done this session

| Task | Merge | Successful main CI |
|------|-------|--------------------|
| T-051 arrival output | #120, `c2c14e0` | 42857131621, including the self-hosted GPU job |
| T-018 bounds web half | #116, `c09eec6` | 42859022010; API half was already merged in #107 |
| T-048 simulation length | #117, `87d963a` | 42859425382 |

- Verified the plugged-in RTX 5050 and started the existing runner through its reviewed VS
  developer-environment helper, hidden, without registering another runner or changing credentials.
  The installed external event-guard hash matched the repository copy. Runner is online.
- Completed T-051's deferred hardware checks: full local CUDA-build CTest **85/85, no skips**,
  including Kresna, all 27 non-vacuous arrival comparisons, deterministic arrival bytes,
  same-device old/new probability bytes and the 23-batch largest-grid case. Four serial
  before/after benchmark pairs measured 6.3-8.4% CUDA cost. CPU timing noise is explicitly qualified.
- Independently reviewed raw GPU logs, archive provenance and all sixteen benchmark medians.
  Full commands and evidence are in `2026-11-10-codex-T-051-gpu-validation.md` and
  `docs/model/benchmarks.md`. No implementation source fix was needed for GPU validation.
- Corrected T-018's missing demo requirement: the mock listing and result share a fixed
  landscape origin/bounds instead of moving the result grid to the ignition. A new unit
  regression failed before the fix. New real-map outside-pixel browser flows verify translated
  rejection, no ignition/submission, and successful recovery in both languages.
- Integrated T-048 after bounds: observed four failing duration submission tests caused by an
  outside ignition, then corrected the test point. Screenshot QA also reproduced Bulgarian
  option-label overflow at desktop and 360 px; minimal wrapping and containment assertions fix it.
- Captured and inspected eight English/Bulgarian, desktop/mobile, light/dark screenshots:
  `docs/demo/screenshots/T-048/README.md`. Independent review approved both web corrections.
- Marked WIL-89, WIL-34 and WIL-86 Done only after their respective merged-main CI passed.
  Archived all three briefs in `agents/tasks/done/` after those merges and checks.

## Decisions made or changed

None. The user resumed the approved T-051 hardware validation and authorized continued task
completion. The targeted engine/web review takeovers preserve existing contracts and design.

## Contracts touched

- `docs/engine-interface.md`: none this session; ADR-0021 was already accepted in #115.
- `docs/api.md`: none.
- `config/spread_model.yaml`: none.

## Tests and checks

- T-051: 69/69 CPU tests previously verified; full local CUDA-build suite 85/85, no skips.
  Exact old/new CPU and CUDA probability SHA256 values match. CUDA compilation targets sm_75
  and sm_120; actual runtime hardware is RTX 5050 sm_120, not GTX 1660 sm_75.
- Main GPU CI: 17 discovered tests, with optional Kresna skipped because ignored rasters are
  absent from the dedicated runner checkout. The separate full local run included Kresna.
  Never describe the main runner result as a no-skip Kresna run.
- Bounds correction: lint/types/locales/build/budget, 47 unit tests and 34 browser tests passed.
- Final combined web: lint/types/99-key locales/build/budget (116.5/120 KiB), 54 unit tests,
  36 browser tests and eight screenshot captures passed. English and Bulgarian labels fit.
- Fresh PR checks and all three main CI runs above passed before completion. The web-only
  merges correctly skipped the GPU job.
- Diff whitespace, SPDX and Conventional Commit checks gate this documentation-only handoff;
  no application code changes are included here.

## Blockers and open questions

- None for these three completed tasks.
- T-052 is still blocked by T-045 even though T-051 is Done. Keep the API storage/queue work
  ordered; do not start animation integration just because its engine dependency finished.
- The four API dependency PRs remain held under T-055 until T-045/T-046. Existing development
  dependency audit findings remain on that issue; this session did not change dependencies.
- Other review holds (#118 comparison, #119 report) are documented in the separate review
  checkpoint/PR #121. They were not silently approved or marked complete in this session.

## Proposals outside scope

None.

## Next three actions

1. [codex] WIL-83 T-045: implement PostgreSQL output storage under ADR-0019.
2. [codex] WIL-84 T-046: follow with remote-worker queue rules and migration ordering.
3. [codex] WIL-90 T-052: consume the committed arrival fixture and ADR-0021 semantics once
   its remaining storage prerequisite is complete.

## Notes for the next session

The primary dirty checkout and other authors' worktrees were left untouched. GPU validation
and old/new binaries/logs remain under `WildfireBG-pr-review/sim/build-arrival-*` for replay.
Web review used the separate `WildfireBG-web-review` worktree. The engine and web owners should
read the targeted takeover checkpoints at their next session. The runner remains available.

GitHub initially omitted current-head checks after the bounds branch synchronization. The
workflow was verified active; a no-source-change validation commit and the existing PR's
reopened event obtained fresh checks. No repository/workflow setting was changed. Final
head checks passed before merge; no CI gate was waived.
