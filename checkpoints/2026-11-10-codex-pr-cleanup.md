# Checkpoint: 2026-11-10, codex, pull request cleanup

- **Agent:** codex
- **Session length:** repository review and cleanup session
- **Sprint:** 1
- **Branch(es):** `fix/T-041-pr-review`, `docs/T-055-pr-cleanup`
- **PR(s):** #113, #114 and #79 (which carries the review correction and this checkpoint)

## Done this session

- Inspected all twelve initially open pull requests and confirmed there were no open GitHub
  issues. Limited the cleanup to those PRs and their existing Linear tasks.
- Reviewed and merged #113, after fixing its missed engine-file rename case. Main run
  42810954162 passed with the GPU job skipped and the gate printing `false`. The earlier
  checkpoint `2026-11-10-codex-pr-review.md` records the reproduction and six passing tests.
- Reviewed and merged #114 after #113. The updated branch passed all applicable CI checks.
  No contract, source, provider account, service purchase or repository setting changed.
- Reviewed #79 source and desktop/mobile screenshots. Fresh local validation passed:
  42 unit tests, 32 Chromium browser tests, lint, typecheck, 90 translation keys in both
  languages, production build and the 115.7 KiB first-screen JavaScript budget (limit 120).
- GitHub refused a formal approval of #79 because the authenticated maintainer account is
  also its author. Recorded the review and the maintainer's approval request in its PR
  conversation instead. Updated its branch with current engine-gate changes for fresh CI.
- Independent review reproduced a nested Back bug: the command menu and reopened phone sheet
  both closed on one Back. The new browser regression failed before the fix and passed after
  a two-line history guard. The reviewer approved the correction; all 32 browser tests passed.
  This targeted web-lane takeover follows the maintainer's review request. No design changed.
- Closed dependency PRs #83, #86, #88, #90 and #92 with reasons, following T-055's major-version
  deferral policy. `docs/process/dependabot-triage-2026-11-10.md` records all nine decisions.
- Left API floor-update PRs #85, #87, #89 and #91 open. Their task explicitly holds them until
  T-045 and T-046 land. Each PR now records that reason; no dependency implementation changed.
- Added the missing T-055 brief and moved the completed T-054 brief to `agents/tasks/done/`.

## Decisions made or changed

No new product decisions. The maintainer requested the priority PR reviews and cleanup.
Major upgrades remain deferred under T-055; existing prerequisite work was not bypassed.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- Gate rename regression failed before the correction and passed afterwards.
- Six gate and Windows runner-guard tests passed locally. Fresh #113 CI and main CI passed.
- Fresh #114 CI passed after updating against main; main run 42811411880 also passed.
- #79: local checks listed above passed. Refreshed CI passed before the review correction;
  the final correction and this checkpoint require fresh PR CI before merge. GitHub and
  Linear hold the final merge/main-CI results.
- No GPU hardware result is claimed: the input gate correctly skipped the job for this work.
- `npm audit` reported 8 moderate and 2 critical development-tool entries, including Vitest
  3.2.7 and transitive tinypool 1.1.1, already present on main. Recorded this on T-055; did not
  apply the proposed major upgrade or assess production exploitability in this cleanup.

## Linear updates

- WIL-91 T-054: Done after main CI passed. Restored In Review temporarily when the integration
  prematurely moved it to Done on merge.
- WIL-74 T-041: restored In Review after the integration moved it to In Progress on the branch
  update. Set Done only once the redesign is merged and main CI passes.
- WIL-94 T-055: remains Todo. Added WIL-83 T-045 and WIL-84 T-046 as actual blockers and left a
  comment explaining the five closures and four held PRs. This checkpoint must not close it.
- No maintainer issue, deadline, milestone or unrelated issue was changed.

## Blockers and open questions

- Four API dependency PRs wait for T-045 and T-046, then a compatibility review, integration
  against latest main and fresh CI. Existing green checks are not sufficient for that later merge.
- Formal self-approval is unavailable on GitHub; the review evidence is in the #79 conversation.

## Proposals outside scope

None. Dependabot configuration and major migrations were left alone.

## Next three actions

1. [codex] WIL-83 T-045: store outputs in PostgreSQL, then WIL-84 T-046 queue work.
2. [claude] WIL-34 T-018: consume API landscape bounds after the redesign is on main.
3. [codex] WIL-94 T-055: revisit #85, #87, #89 and #91 after the two API prerequisites.

## Notes for the next session

The web owner should review the five major-upgrade deferrals and the nested Back correction
at its next session. A minor existing toast issue remains: a visible Undo sentence retains
its original language when the user changes languages; buttons translate immediately. The
reviewer classified it Minor, and it was left for the web owner. The existing dirty primary checkout and other
worktrees were left untouched. The GitHub connector was read-only for writes in this session;
the already-authenticated GitHub CLI performed the authorized mutations.
