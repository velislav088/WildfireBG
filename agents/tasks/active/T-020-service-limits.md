# T-020: Public service limits: rate limit, caps, CORS

- **Status:** In Review — [PR #64](https://github.com/velislav088/WildfireBG/pull/64)
- **Owner:** agent:codex
- **Sprint:** 2
- **Depends on:** M-04; maintainer explicitly authorized starting with existing defaults
- **Linear issue:** [WIL-46](https://linear.app/wildfirebg/issue/WIL-46)
- **Related ADRs:** none
- **Branch:** `feat/T-020-service-limits`

## Goal

A public service cannot be knocked over by one visitor. The limits decided in M-04 are enforced and tested.

## Scope

API limits, trusted proxy address handling, local launcher proxy settings,
configuration examples, API implementation
documentation and translated web error coverage. No engine, model or contract changes.

## Acceptance criteria

Verbatim from Linear:

- [ ] Per-address run limit (default 30 per hour) returns the documented `rate_limited` error with `Retry-After`.
- [ ] Caps on members, grid size and duration return `limit_exceeded` before any work starts.
- [ ] CORS allows only the configured origin.
- [ ] Request body size is limited.
- [ ] The web app shows a translated message for each of these errors.
- [ ] Tests cover every limit. No contract change is needed; if one is, stop and ask. CI is green.

## How to test

From `api/`: `ruff check .` and `pytest -q`; use real temporary PostgreSQL and
the existing fake engine fixture. From `web/`: `npm run lint`, `npm run
typecheck`, `npm test -- --run`, `npm run check:locales`, `npm run build`.

## Notes for the agent

Use the existing stable error codes only. Behind Caddy, take the client address from the trusted proxy header and test that a forged header from outside does not bypass the limit. Branch: `feat/T-020-service-limits`.

M-04 is undecided. The maintainer authorized the existing `.env.example` defaults:
30 runs/hour/address, 2000 members and grid dimension 512. M-04 may change these
numbers. Preserve the v1 duration maximum of 1000 steps and error envelope.

## Done when

The definition of done holds, the PR is merged and main CI is green.
