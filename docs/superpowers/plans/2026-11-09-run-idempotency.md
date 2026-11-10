# Run idempotency implementation plan

**Goal:** Replay a keyed run submission for 24 hours without enqueueing a duplicate.
**Architecture:** Optional header, service normalization/early replay, atomic
PostgreSQL digest reservation with advisory lock before the existing client lock.
**Tech stack:** FastAPI/Pydantic, psycopg/PostgreSQL, pytest.
**Spec:** ADR-0017; session item D authorized after bounds PR #107 merged.

## Constraints and review focus

Preserve existing error codes and unkeyed behavior. API/contract only; no web,
engine or other contract changes. Check concurrent same-key/conflicting submits,
fixed expiry, validation/rate rollback, seed identity and terminal-state replay.

## Steps

- [x] Add repeated/conflicting/concurrent/expiry/header/CORS tests and run red:
  12 failed / 2 passed, proving duplicate creates and absent header contract.
- [x] Add migration 0002, queue replay/reservation and service/header integration.
- [x] Verify targeted tests, rollback/race/boundary cases and full suite/lint: 148 passed / 3 skipped.
- [x] Update API docs/README; independent review approved; PR #110 opened.
- [ ] Merge only with final checks green and verify main (results recorded on WIL-81).

## Implementation rulings

Global key namespace is independent of IP so changing networks cannot duplicate
a retry. Conflict uses 409 invalid_request to keep the enum stable. Expiry is
fixed at acceptance, with lazy replacement and no extension on replay. Execute
inline under the session's instruction to continue without approval pauses.
