# Checkpoint: 2026-11-09, codex, dependency follow-up

- **Agent:** codex
- **Session length:** one limited-usage session
- **Sprint:** 1 / 2
- **Branch(es):** chore/WIL-73-dependabot-triage; existing dependency branches
- **PR(s):** #65 through #72; policy PR #81

## Done this session

- Checked WIL-25, WIL-31 and WIL-78 descriptions, relations and decision comments
  before selecting work. No fully answered prerequisite.
- WIL-73 In Progress: closed major upgrades #65, #69, #70, #71 and #72 with
  individual reasons. Added major-only ignores and removed nonexistent labels.
- Merged #66 rasterio, #67 Playwright and #68 Pydantic after green applicable checks.
  New merge commits dc2f907, f3ca5dc and c1b954b are authored under velislav088.
- Full individual decisions and upstream compatibility notes:
  docs/process/dependabot-followup-triage.md.
- WIL-70 optional queue benchmark deferred to conserve usage; no partial
  implementation or invented measurements. WIL-51 waits for the 1 December freeze
  review and remains documentation-only unless the maintainer approves code.

## Decisions made or changed

- No ADR or repository settings changed. No purchases.
- Maintainer/open Linear IDs are omitted from PR bodies; PR links go into Linear.
- No frontend source or UI flows edited. PR #79 had green applicable CI when checked.

## Contracts touched

- docs/engine-interface.md: none
- docs/api.md: none
- config/spread_model.yaml: none

## Tests and checks

- YAML parses; 13 major-only ignore rules; existing deferred packages retained;
  no custom nonexistent labels. git diff --check passes.
- SPDX check: 92 tracked source files pass.
- #66 engine failure was an upstream nlohmann/json HTTP 504, before tests.
  Failed-job rerun passed; API, web and E2E were green.
- #67 and rebased #68 all applicable checks green, including E2E. GPU job intentionally skipped
  by the existing gate; no GPU test claimed.
- Policy PR #81 and latest post-merge main verification pending at checkpoint update;
  final status is recorded in the WIL-73 comment.

## Blockers and open questions

- [maintainer] WIL-25 M-05, due 12 Nov: bounds remain undecided; only origin was
  approved. WIL-34 T-018, due 15 Nov, stays blocked.
- [maintainer] WIL-31 M-04, due 18 Nov: provider/size/budget, domain, worker
  connectivity, CPU fallback and public caps await answers. Then WIL-39 T-014
  (due 28 Nov), WIL-48 T-023 and WIL-49 T-024 proceed in that order.
- [maintainer / integration admin] WIL-78 M-17 remains NO-GO: plan/billing and
  Actions allowance, private-access integration proof and authenticated homelab
  access are missing. Maintainer/engine owner must finish WIL-80 first.
  No visibility change or unrequested readiness rerun.
- WIL-73: #68 rebased and passed all applicable checks before merge; policy #81 and latest main verification remain.

## Proposals outside scope

- None.

## Next three actions

1. [codex] WIL-73: finish compatible-minor integration, policy PR and green main.
2. [maintainer] WIL-25 / WIL-31: answer bounds and deployment decisions.
3. [maintainer] WIL-78 / WIL-80: clear access/billing and homelab gates; request
   a T-044 recheck when evidence exists.

## Notes for the next session

- Original dirty T-019 checkout preserved. Policy worktree: WildfireBG-wil73.
- GitHub connector writes returned 403; authenticated gh under velislav088 works.
- Usage left: account quota is not exposed by the available tools. Conservative
  planning estimate: enough for this triage closeout, not another implementation;
  stop after closeout and leave the optional benchmark for a fresh session.

