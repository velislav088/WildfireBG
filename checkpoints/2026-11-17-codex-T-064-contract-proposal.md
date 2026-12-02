# Checkpoint: 2026-11-17, codex, T-064 contract proposal

- **Agent:** codex
- **Session length:** short session, including lane selection and required reading
- **Sprint:** 1
- **Branch(es):** `feat/T-064-cluster-api`
- **PR(s):** draft proposal on this branch; link recorded on WIL-106

## Done this session

- Selected the api lane with the maintainer. Read the required instructions from
  current `origin/main`; the primary checkout is an old branch with local changes
  and was left untouched.
- Verified main at `1b24136` contains queue rules `347c8d3` and arrival-time
  route `1b24136`. Listed current lane Todo issues and selected WIL-106 T-064.
- Created a fresh worktree from main. Restored the missing active brief directly
  from Linear, preserving its acceptance criteria.
- Proposed ADR-0025 with exact endpoint and metadata text for acceptance before
  implementation. No runtime code or existing API contract changed.
- Commented on WIL-106. The draft PR does not complete this issue.

## Decisions made or changed

- ADR-0025 is Proposed, not Accepted. Separate public identity, idle heartbeat,
  registry, cache boundaries, retention-safe totals and legacy behavior are proposals.
- Source inspection found that T-046 has only run-lease heartbeat; idle worker
  discovery requires the registry in this proposal.

## Contracts touched

- `docs/engine-interface.md`: none.
- `docs/api.md`: unchanged; exact additions proposed in ADR-0025.
- `config/spread_model.yaml`: none.

## Tests and checks

- Both prerequisite ancestor checks returned exit code 0.
- `git diff --check` passed before commit.
- Documentation only: API and Playwright checks were not run, and no runtime or
  two-machine acceptance criterion is claimed. Draft PR CI remains to be checked.

## Blockers and open questions

- Manager or maintainer acceptance of ADR-0025 is required before contract edits.
  No self-acceptance under the manager's delegated authority.
- Implementation and two-machine evidence are outstanding. Consumers must not
  treat the proposed schema as accepted until the ADR status changes.

## Proposals outside scope

- None. Open review-backlog PRs remain assigned to T-062; this session did not
  merge them or claim that their findings are resolved.

## Next three actions

1. [manager/maintainer] WIL-106 T-064: review the exact ADR-0025 proposal and record acceptance or corrections on its PR.
2. [codex, api] WIL-106 T-064: after acceptance, implement the registry, fenced summaries, routes, privacy tests and mocked API in this same branch and PR; obtain independent review and two-machine evidence.
3. [codex, api] WIL-107 T-066: inspect blockers and take the next eligible lane task after T-064 is in review; obtain its own accepted ADR.

## Notes for the next session

- Worktree: `C:/Users/Gigabyte/Projects/WildfireBG-t064`.
- No deployment changes, host commands or other-container operations occurred.
- No private network details or credentials were added. Config examples and
  public worker labels must remain generic.
- Recheck ADR and migration numbering against latest main before implementation
  and merge. Do not put other open Linear issue ids into the PR body or commits.
