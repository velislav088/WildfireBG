# T-076: Public API page: OpenAPI and examples

- **Status:** In progress; public deployment evidence pending T-014
- **Owner:** agent:codex, api lane; reviewer: Claude Code
- **Sprint:** 2
- **Depends on:** T-014 for deployed validation; maintainer allows work from main
- **Linear issue:** WIL-110
- **Related ADRs:** none; existing API contract is unchanged
- **Branch:** `feat/T-076-public-api-docs`

## Goal

Make the REST API visible and usable by third parties, with examples and evidence
of interoperability. Keep the current HTTP contract unchanged.

## Scope

- Serve OpenAPI and interactive documentation on the same origin through Caddy.
- Write a short API guide with three curl and Python examples, limits and versioning.
- Record a GeoTIFF result opened in QGIS with one screenshot.
- Prove that CI fails on a deliberate difference between documented and generated routes.
- No UI, engine, model or telemetry implementation.

## Acceptance criteria

- [ ] The documentation is reachable on the deployed site.
- [ ] The examples run exactly as written against the public site.
- [ ] The CI check fails on a deliberate mismatch.

## Implementation plan

1. Add mutation tests for the existing contract guard: a missing route, extra route,
   and changed HTTP method must fail. Keep ordinary prose out of endpoint detection.
2. Factor the route comparison in `api/tests/test_contract.py`, preserving existing
   error-code and schema assertions. CI already executes this test through pytest.
3. Add `docs/api-guide.md` and link it from `api/README.md`. Use a runtime-supplied
   origin, never a committed deployment address. Explain input selection and errors.
4. Coordinate the Caddy route with T-014 after its deployment files land; never edit
   the deploy lane's open branch. Then validate public examples and record QGIS evidence.
5. Run Ruff, formatting and full API pytest with PG_BIN and worktree-local basetemp
   before pushing. Open a draft PR while deployment criteria remain incomplete.

## How to test

From `api/`, with PG_BIN set: `ruff check .`, `ruff format --check .`,
`pytest -q --basetemp=<absolute worktree-local directory>`.
Mutation tests must raise assertion failures with route differences; the unmodified
contract must pass against generated OpenAPI. Public evidence remains separate.

## Done when

All three acceptance criteria and the repository definition of done hold. Local
fake-engine tests cannot prove deployed availability or QGIS interoperability.
