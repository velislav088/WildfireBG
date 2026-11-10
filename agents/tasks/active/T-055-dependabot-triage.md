# T-055: Triage the nine open Dependabot pull requests

- **Status:** Todo; five major migrations closed, four API updates held for prerequisites
- **Owner:** agent:codex
- **Sprint:** 1
- **Depends on:** T-045 and T-046 before the API updates can merge
- **Linear issue:** WIL-94
- **Related ADRs:** none
- **Branch:** `docs/T-055-pr-cleanup`

## Goal

Resolve all nine dependency pull requests open on 10 November before the feature freeze.
Linear holds the complete acceptance criteria. Decisions so far are recorded in
`docs/process/dependabot-triage-2026-11-10.md`.

## Scope

- Merge compatible updates only after updating against current main and green applicable CI.
- Close major migrations with a reason and defer them until after the competition.
- Do not fix application code to accommodate major upgrades.
- Do not change Dependabot configuration without the maintainer's agreement.

## Acceptance criteria

- [ ] All nine PRs (#83, #85 through #92) are merged or closed, with a reason in the triage note.
- [ ] Every merge follows the maintainer's instruction, current-main integration and green checks.
- [x] The five web major upgrades are closed under the existing policy; the web owner is named
  in the checkpoint for its next-session review.
- [ ] Main CI is green after the final dependency merge.

## Current handoff

Closed: #83, #86, #88, #90 and #92. Still open: #85, #87, #89 and #91. T-045 and T-046
are Todo and explicitly block this task in Linear. Do not mark this issue Done when the
session checkpoint merges: it records partial triage and closes none of the remaining updates.

The four API updates had green checks on inspection, but require a compatibility review and
fresh checks after their prerequisites land. GeoTIFF 3 was deferred; any future upgrade must
also complete the real-browser run required by the Linear brief.
