# Checkpoint: 2026-11-17, codex, api lane T-076 and PR 144 review

- **Agent:** codex
- **Session length:** continuation after the T-064 contract proposal
- **Sprint:** 1 / 2
- **Branch(es):** `feat/T-064-cluster-api`, `feat/T-076-public-api-docs`
- **PR(s):** #143; #144 reviewed and subsequently merged by the docs lane; #146 (draft)

## Done this session

- Reviewed #144 at `1f938dc` and posted one P2: the arrival-time output contract
  row split across lines. Also advised narrowing the forest claim and correcting
  the statement that GPU checks run on PRs. At `7fb335d` all these were fixed;
  posted a rereview with no blocking findings. Did not merge it. The docs lane
  subsequently merged it as `e985b951`; main CI was still running at handoff.
- Built the review head with MSVC Release and ran all 72 CTest tests successfully,
  including unchanged reference raster hashes and determinism. Ran the six
  standalone time-scale tests and reproduced 12 seconds. The Bulgarian PDF
  builder reports five pages and four existing TODO markers; no visual inspection
  of every page was performed. No CUDA execution was performed.
- Read Claude Code's review of #143 and responded in `c09d539`: exact engine metric
  sources, unchanged metadata device presence and per-process worker identity.
  The ADR remains Proposed; the maintainer leaves acceptance to the manager.
- Checked T-066 eligibility and commented on its overlap with T-064's contract/mock
  files. Left it Todo. Inspected T-055 but made no change or decision on it.
- Started T-076's independent portion from fresh main `8e14ae0`, as the maintainer's
  handoff permits. Linear still records deployment as a blocker for public evidence.
- Restored T-076's missing brief from Linear. Added a client guide and README link,
  plus three curl/Python examples and explicit remaining deployment/QGIS checks.
- Strengthened the existing CI-executed route guard. It reads endpoint headings,
  handles all OpenAPI HTTP methods and ignores path-level schema metadata. Added
  deliberate missing/extra/method mutation tests and an exact Python-snippet
  integration test against the local PostgreSQL-backed fake-engine API.
- No Caddy file is on main yet. Did not copy or modify T-014's open deployment
  source. Documented the exact paths that must precede its SPA fallback.

## Decisions made or changed

- None accepted. ADR-0025 still needs manager acceptance.

## Contracts touched

- `docs/api.md`: none.
- `docs/engine-interface.md`: reviewed only, not changed by this session.
- `config/spread_model.yaml`: reviewed only, not changed by this session.

## Tests and checks

- Route guard red run failed on the missing helper; after implementation all five
  focused guard tests pass. Missing route, extra route and changed method each
  trigger an assertion with route differences.
- All three Python guide examples execute unchanged in the local integration test;
  the downloaded TIFF matches the stored output. This is not public-site evidence.
- API Ruff and format checks pass. Final full API pytest result recorded below.
- `PG_BIN` points to the existing portable PostgreSQL binaries. `PYTHONPATH` points
  to this worktree's API; all pytest basetemp paths are inside this worktree.
- Earlier full API run before adding the guide test: 218 passed, 3 skipped.
- Final full API run: 219 passed, 3 skipped, one existing Starlette/httpx
  deprecation warning; 139.51 seconds. Ruff and formatting pass (27 files).
- Documentation/source whitespace check passes. Public curl execution, QGIS
  screenshot and deployed interactive-doc checks have not been performed.

## Blockers and open questions

- T-064: manager acceptance of revised ADR-0025; runtime work is still pending.
- T-076: T-014 must land before Caddy changes and public-site/QGIS evidence.
  Do not mark T-076 Done or merge this partial task as a complete feature.
- T-090: merged by the docs lane; main GPU CI must still be verified. The integration
  moved the issue to Done while main CI was running; restored In Review and commented.

## Proposals outside scope

- None.

## Next three actions

1. [manager] WIL-106 T-064: rereview and accept the revised ADR-0025 on #143.
2. [codex, api] WIL-110 T-076: obtain Claude Code review, then finish Caddy exposure,
   public examples and QGIS evidence after deployment, in this same task PR.
3. [claude, docs] WIL-136 T-090: verify all CI, including GPU, on main `e985b951`
   before closing the task.

## Notes for the next session

- T-076 worktree: `C:/Users/Gigabyte/Projects/WildfireBG-t076`.
- Detached review worktree: `C:/Users/Gigabyte/Projects/wf-review-144`.
- The review worktree has ignored build/PDF artifacts and a junction to T-058's
  web dependencies used only for PDF generation. Do not recursively remove the
  dependency junction's target. No product source changed in that checkout.
- All touched Linear issues received comments; no due date, milestone, maintainer
  issue or blocker relation was changed. No private addresses or credentials added.
