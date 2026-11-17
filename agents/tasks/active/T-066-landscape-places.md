# T-066: Settlements for each landscape, and their API route

- **Status:** Contract proposal in review; implementation not started
- **Owner:** agent:codex, api/data lane takeover; reviewer: Claude Code
- **Sprint:** 1
- **Depends on:** none formally; serialize contract/mock edits after T-064
- **Linear issue:** WIL-107
- **Related ADRs:** proposed ADR-0026
- **Branch:** `feat/T-066-landscape-places`

## Goal

The app can say which towns and villages a fire would reach, and roughly when,
using settlement points inside each landscape.

## Scope

- A script in `scripts/data/` extracting OpenStreetMap populated places for a
  landscape's bounds: Bulgarian/Latin names, city/town/village, population when
  known and the point. It must work for the Bulgaria-wide tiles too.
- `places.geojson` beside each landscape, with source, date and checksum in its
  manifest. No raw OpenStreetMap data committed.
- ODbL source row and attribution before use; attribution shown in the web footer.
- Cacheable `GET /v1/landscapes/{id}/places`, exact text from an accepted ADR.
- Mock route and tests. No UI or model changes in this takeover.

## Acceptance criteria

- [ ] Kresna returns its settlements with Bulgarian names; synthetic returns empty.
- [ ] Extract is pinned by checksum and rebuilt with one command.
- [ ] Mock route exists; tests pass and CI is green.

## How to test

Data fixtures exercise extraction/rebuild, checksums and names. API integration
tests verify GeoJSON/cache headers, conditional reads, error/privacy behavior.
Check actual Kresna output separately. Run pre-push API Ruff/format/pytest with
PG_BIN and worktree-local basetemp; Playwright under the shared e2e lock after
mock changes. A merge touching data scripts needs the laptop runner online and
the merge-commit GPU job checked.

## Notes for the agent

Claude Code, as manager, accepts the ADR before `docs/api.md` changes. Claude
Code reviews the data-lane takeover. T-034 consumes the data and owns map UI.

## Done when

All acceptance criteria and `agents/shared/definition-of-done.md` hold. A proposal
does not complete this issue.
