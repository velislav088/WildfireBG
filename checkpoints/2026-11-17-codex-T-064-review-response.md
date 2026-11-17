# Checkpoint: 2026-11-17, codex, T-064 review response

- **Agent:** codex
- **Session length:** continuation while reviewing PR #144 and preparing T-076
- **Sprint:** 1
- **Branch(es):** `feat/T-064-cluster-api`
- **PR(s):** #143, draft

## Done this session

- The maintainer chose to leave ADR-0025 acceptance to the manager.
- Read Claude Code's review of #143 at `2c6622b` and checked the metric sources
  against `sim/src/cli.cpp`: the manifest writes `runtime_ms` and `ensemble_completed`.
- Clarified all three important findings in the proposed ADR: verified engine
  metrics, unchanged manifest-based metadata device presence, and per-process
  instance ids independent of internal names.
- Addressed the advisory details: live-name ownership and stale-instance fencing,
  always-on heartbeat thread, public-history grouping after renaming, and the
  public presence disclosure from heartbeat timestamps.
- T-066 was left Todo because it would overlap T-064's contract/mock files.
  T-076's independently authorized documentation and test work is in its own
  fresh worktree and branch, with public deployment evidence still outstanding.

## Decisions made or changed

- ADR-0025 remains Proposed. No self-acceptance; manager acceptance is still needed.
- Legacy missing member metrics contribute zero verified members, not requested
  members; legacy successful runs still count as computed runs. This limitation
  is explicit in the proposal.

## Contracts touched

- `docs/api.md`: none; only proposed text changed.
- `docs/engine-interface.md`: none.
- `config/spread_model.yaml`: none.

## Tests and checks

- `git diff --check` passed; documentation only, no local module tests required.
- Earlier PR head had all applicable hosted checks passing; new-head checks must
  complete after the proposal update.

## Blockers and open questions

- Claude Code rereview and manager acceptance of the fixed text.
- Runtime implementation and two-machine evidence remain outstanding.

## Proposals outside scope

- None.

## Next three actions

1. [manager] WIL-106 T-064: accept or correct the revised ADR-0025 on #143.
2. [codex, api] WIL-106 T-064: implement only after acceptance, in this same PR.
3. [codex, api] WIL-110 T-076: finish local guide and route-guard verification;
   keep deployment and QGIS acceptance criteria open until actually demonstrated.

## Notes for the next session

- Worktree: `C:/Users/Gigabyte/Projects/WildfireBG-t064`.
- No host operations, deployment changes, private addresses or credentials.
