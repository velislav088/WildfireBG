# ADR-0017: Idempotent run creation for 24 hours

- **Status:** Accepted
- **Date:** 2026-11-09
- **Deciders:** velislav088 (authorized in the session request)
- **Related:** `docs/api.md`, WIL-81

## Context

A client can lose the submission response and retry, creating two runs with
different server seeds. The maintainer requested idempotency after the landscape
bounds API merge, with a 24-hour window and unchanged stable error codes.

## Decision

`POST /v1/runs` optionally accepts one `Idempotency-Key` header: 1–128 visible
ASCII characters without spaces, case sensitive. Its namespace is global to this
API, independent of client address. Clients should generate a fresh random key
for each intended run. Without a key, each accepted request creates a new run.

The first successful queue insertion reserves the key for a fixed 24 hours.
Matching normalized request data returns HTTP 202 with the original run id, seed,
self link and current state, including terminal states. Server-generated seeds
are not part of the comparison. Normalize through the validated request model;
property order and equivalent numeric representations do not matter, and omitted
and null seed are equivalent. Replays do not consume submission rate allowance
or revalidate landscape availability. Normal request shape/body limits still apply.

A different valid payload under an unexpired key returns HTTP 409 with the existing
`invalid_request` code. Invalid or duplicate key headers return 422 with that code.
Unaccepted submissions reserve no key. Expired keys can be reused for a new run,
subject to normal validation and rate limits; retries do not extend expiry.

Store only a SHA-256 digest of the key, referencing the run in PostgreSQL. Use a
transaction-scoped advisory lock per digest to serialize duplicate creates across
processes, then the existing client rate-limit lock. Insert the run and reservation
in the same transaction. Recheck under the lock after an optional fast replay
lookup, so concurrent retries cannot enqueue twice. Use database wall time for
expiry checks after lock waits. Permit the header in CORS; never log its value.

## Alternatives and consequences

An in-memory cache would lose guarantees on restart and across API processes.
Client-address scoping would create duplicates when a retry changes network.
Reusing request hashes as keys would prevent intentional identical runs. A
PostgreSQL reservation keeps the existing queue authoritative and needs one small
additive migration. Expired entries are replaced lazily for that key and cascade
when their run is deleted; they do not keep a key reserved after expiry.

The HTTP contract changes additively and the error-code enum stays unchanged.
This guarantees one run record for repeated submissions, not exactly-once engine
execution across existing worker lease expiry/recovery.
