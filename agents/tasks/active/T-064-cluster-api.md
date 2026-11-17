# T-064: Cluster API: workers, run timing and totals

- **Status:** Implementation in review; two-machine evidence blocked on tailnet access
- **Owner:** agent:codex, api lane; reviewer: Claude Code
- **Sprint:** 1
- **Depends on:** T-046 (merged in #136)
- **Linear issue:** WIL-106
- **Related ADRs:** ADR-0019, accepted ADR-0025
- **Branch:** `feat/T-064-cluster-api`

## Goal

Show the distributed system at work: online workers, the machine that computed a run,
its timing, and aggregate computation, without exposing private machine details.

## Scope

- Propose the exact contract in an ADR, for acceptance under the maintainer's
  delegation of 16 November. Only then apply its text to `docs/api.md`.
- Add `GET /v1/workers` and `GET /v1/stats`, backed by PostgreSQL and briefly cached.
- Add public worker identity, queue position and complete terminal timing to run metadata.
- Extend worker heartbeat persistence and preserve summary data after output retention.
- Update `web/e2e/mockApi.ts` with the new routes.
- Keep `WILDFIRE_WORKER_NAME` internal. Use a separate public-name setting.
- No UI, engine, deployment or model changes.

## Acceptance criteria

- [ ] Two workers on two machines appear with their devices. Stopping one shows it offline within about a minute.
- [x] A finished run names the worker that computed it (PostgreSQL/API integration test).
- [x] A test proves that no private host detail is in any response.
- [x] `docs/api.md` has exactly the ADR's text. `web/e2e/mockApi.ts` has the new routes.
- [ ] Tests pass. CI is green.

## How to test

Before each implementation push, from `api/`, set `PG_BIN` to the local PostgreSQL
binary directory, then run `ruff check .`, `ruff format --check .`, and
`pytest -q --basetemp=<absolute directory inside this worktree>`.
Run `npm run test:e2e` from `web/` after changes to the mocked API.
Use database integration tests for lease loss, idle heartbeat, cache expiry,
retention, aggregate accounting and deliberately private internal worker names.
Record a two-machine check separately; fake-engine tests do not prove it.

## Notes for the agent

T-046 has run-lease renewal, not an idle-worker registry. Add the latter here;
do not change its queue scheduling or lease ownership rules. Preserve fencing
when recording completion summaries. Legacy rows must never disclose their
internal `runs.worker` value. An accepted ADR is required before contract edits.

## Done when

The definition of done holds, including independent review, green checks and
green main CI after merge. A proposal-only PR does not complete this issue.
