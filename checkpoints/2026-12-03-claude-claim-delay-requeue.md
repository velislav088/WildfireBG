# Checkpoint: 2026-12-03, claude, claim delay counted from the requeue

- **Agent:** claude
- **Session length:** about 1.5 hours
- **Sprint:** 2
- **Branch(es):** `fix/T-038-claim-delay-after-requeue`
- **PR(s):** opened this session (WIL-70)

## Done this session

- Fixed the takeover race measured on the real stack: the claim delay counted from `runs.created_at`, so a run requeued after a GPU worker died could be taken at once by the CPU worker (delay 3 s). New column `runs.queued_at` (migration 0006, backfilled from `created_at`), set again in `requeue_expired`; `claim` uses it in the delay condition. `ORDER BY created_at, id` is unchanged.
- The `wildfire_worker` role has table-level `SELECT, UPDATE` on `runs`, so no grant change was needed; the worker-role test now claims with a delay and requeues as that role.
- The old test "a requeued run is not delayed again" asserted the opposite behaviour and was replaced.

## Decisions made or changed

- Addendum to ADR-0019 section 4 (no new ADR).

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none (`queued_at` is internal, not in any response)
- `config/spread_model.yaml`: none

## Tests and checks

- API suite: 255 passed, 3 skipped before the role-test addition; the queue and worker-role files (41 tests) pass after it. ruff check and format clean.
- Postgres 16 test binaries from `C:\Users\Gigabyte\tools\pg16x` (the `api/.venv` of the main checkout was empty).

## Blockers and open questions

- Not run: a real failover on the stack with the fix (needs the deploy and both GPU machines on).

## Proposals outside scope

- none

## Next three actions

1. [claude] [WIL-70 T-038] After merge: deploy, then repeat the takeover test (4 runs) to confirm the CPU worker never wins.
2. [claude] [WIL-111 T-077] Review and merge the security hardening (#188); it also touches queue.py.
3. [maintainer] [WIL-135 M-26] A restart test and a hotspot test with an agent.
