# T-052: Serve the arrival-time raster through the API

- **Status:** Blocked (by T-045; T-051 is merged, #120)
- **Owner:** agent:claude (lane takeover from Codex on 12 November; Codex reviews)
- **Sprint:** 2
- **Depends on:** T-051, T-045
- **Linear issue:** WIL-90
- **Related ADRs:** ADR-0021 (from T-051), ADR-0019
- **Branch:** `feat/T-052-arrival-time-api`

**Assignment, 12 November 2026.** The maintainer asked for more of the remaining work to go to
Claude Code. This task moves from Codex to Claude Code as a lane takeover
(`agents/README.md`, "Assignment from 12 November"). Codex reviews the pull request before it is
merged. Scope and acceptance criteria are unchanged.

**Moved forward, 12 November 2026.** The maintainer said that watching the fire grow (T-053) is
what he wants to see in the demo. T-053 waits for this task, so it is now due on 18 November,
directly after T-046, instead of 22 November. The change to `docs/api.md` is a contract change:
it needs the maintainer's approval on the pull request and is not merged without it.

## Goal

A client can download the arrival-time raster of a succeeded run, so the web app can animate the
spread (decision M-16). Date gate: merged by 27 November, or cancelled.

## Scope

**In scope**

- `api/`: the third name in the output allowlist (T-045), the route, the optional result field,
  tests, `api/README.md`.
- `docs/api.md`: one additive, optional route and one optional result field. This is a contract
  change. It is made in this PR under the ADR written for it (the API section of ADR-0021, or a
  short follow-up ADR if ADR-0021 covers only the engine), and the maintainer approves it on the
  PR.

**Out of scope**

- `sim/`, `web/`. Any change to existing routes, fields or error codes.

## Acceptance criteria

- [ ] The worker stores `arrival_time_mean.tif` (the name fixed by ADR-0021) with the other outputs when the engine wrote it. A run from an engine that did not write it still succeeds.
- [ ] `GET /v1/runs/{id}/arrival_time.tif` returns the stored bytes with media type `image/tiff`. It answers `409 run_not_ready` when the run has not succeeded, and `404 run_not_found` when the run has no such file.
- [ ] `GET /v1/runs/{id}/result` gains an optional `arrival_time_url`, present only when the file exists.
- [ ] `docs/api.md` documents both additions as optional. The contract test passes. No existing field, route or error code changes.
- [ ] The no-data value and units stated in `docs/engine-interface.md` are repeated in `docs/api.md` so a client needs one document.
- [ ] `ruff check .` and `pytest -q` pass. CI is green.

## How to test

```
cd api
ruff check .
pytest -q
```

Use the arrival fixture that T-051 names in its checkpoint. Cover: a run with the file, a run
without it (older engine), a run that has not succeeded.

## Notes for the agent

- The worker uploads a fixed allowlist of names (ADR-0019). This task adds one optional name:
  missing is not an error.
- `arrival_time_url` must be absent, not null, when there is no file: the route models use
  `response_model_exclude_unset` in the same way as the optional `device` field (ADR-0015).
- The contract test treats backticked lowercase words after the "Error codes" heading of
  `docs/api.md` as error codes. Put the new text above that heading.
- Migration `0005` is reserved for this task, but none should be needed: `run_outputs` already
  stores files by name.
- The fake engine in the tests must be able to write the third file, behind a flag.
- Tell Claude Code, in the checkpoint, the exact field name and route for T-053.

## Done when

Definition of done holds, the criteria above are met, and the maintainer approved the
`docs/api.md` change on the PR.
