# Run creation idempotency

- Linear: WIL-81
- Owner: codex
- Status: In Review (PR #110; complete on green merge and main verification)
- Branch: `feat/WIL-81-run-idempotency`
- Authorization: session item D, after landscape bounds PR #107 merged.

## Scope and acceptance

POST run creation accepts Idempotency-Key. Same key/payload within 24 hours returns
the same run/seed without a second queue record. Conflicting keys use stable error
codes. Own ADR-0017, docs/api.md update, repeated/conflicting/concurrent/expiry tests.
No web/report/engine changes. One PR; green checks before merge. See ADR-0017 for
normalization, header limits, database locking, expiry and replay semantics.
