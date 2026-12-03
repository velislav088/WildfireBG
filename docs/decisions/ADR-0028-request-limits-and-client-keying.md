# ADR-0028: Request limits, a queue cap and the client key

- **Status:** Accepted on 3 December 2026 by the maintainer in the manager session (proposed the
  same day; contract freeze of 27 November). `docs/api.md` carries the text below.
- **Date:** 2026-12-03
- **Deciders:** Accepted by the maintainer; proposed by Claude Code in T-077.
- **Related:** T-077, T-087, ADR-0017, ADR-0025, `docs/api.md`, `docs/security.md`

## Context

`docs/api.md` limits new runs per client address to 30 in a rolling hour, answering
`429 rate_limited` with `Retry-After: 3600`. The security audit of T-077 (`docs/security.md`)
found three gaps around it:

1. An IPv6 visitor normally owns a whole `/64` and can rotate addresses inside it, getting a
   fresh budget from each one.
2. Nothing bounds the queue as a whole. A few addresses can queue enough large runs to keep every
   worker busy for hours.
3. Only submissions are limited. Every other request opens a database connection, and
   `/v1/health` starts the engine.

The implementation in T-077 closes them using only statuses and error codes the contract already
lists: OpenAPI declares the shared error model for `429` and `503` on every route, and
`rate_limited` and `service_unavailable` are stable codes. The wording of the contract should
still say what a client can now meet.

## Decision

Add three rules to the conventions of `docs/api.md`:

- **Client.** A client is one IPv4 address, or one IPv6 `/64` network. An IPv4-mapped IPv6
  address counts as its IPv4 address. Every per-client limit counts by this key.
- **Request limit.** `WILDFIRE_REQUEST_LIMIT_PER_MINUTE` (default 1,800, `0` turns it off) limits
  requests of any kind per client, in bursts of up to a sixth of it. Above it, any route answers
  `429 rate_limited` with the seconds to wait in `Retry-After`. The submission limit keeps
  `Retry-After: 3600`.
- **Queue cap.** With `WILDFIRE_MAX_QUEUED_RUNS` runs queued (default 100), `POST /v1/runs`
  answers `503 service_unavailable` with `Retry-After: 60` and queues nothing. An idempotent
  replay (ADR-0017) still answers as before.

Proposed text for the Conventions list, after the submission limit:

> - A client is one IPv4 address or one IPv6 `/64` network.
> - `WILDFIRE_REQUEST_LIMIT_PER_MINUTE` limits requests of any kind per client
>   (default 1,800 a minute). Above it, the API returns `429 rate_limited` with
>   `Retry-After` in seconds.
> - When `WILDFIRE_MAX_QUEUED_RUNS` runs are queued (default 100), `POST /v1/runs`
>   returns `503 service_unavailable` with `Retry-After: 60`.

## Consequences

- One visitor can no longer multiply its budget with IPv6 addresses. Visitors who share one
  network address (a school, a jury) share one budget, as with IPv4 behind NAT before; the
  operator can raise `WILDFIRE_RATE_LIMIT_PER_HOUR` for an event.
- The web app already shows `429` and `503` as errors with their stable codes. A full queue is
  temporary, and the answer says when to try again.
- The request budget is kept in the API process's memory: it resets on restart, and several API
  processes would each keep their own. The stack runs one.
- `runs.client_address` stores the key, so an IPv6 run records its `/64`, not the full address.

## Alternatives considered

- **Count IPv6 by full address.** Keeps the old behaviour and the bypass.
- **Count IPv6 by `/48` or `/56`.** Closer to what some providers assign to a site, but it would
  merge unrelated mobile users who share a larger block. `/64` is the smallest block a single
  subscriber normally receives.
- **Rate limiting in Caddy.** Needs a third-party Caddy module and a custom build; the API
  already knows the trusted client address.
- **No queue cap, only per-client limits.** Does not bound the work many addresses can queue.
