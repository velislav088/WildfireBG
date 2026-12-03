# Checkpoint: 2026-12-02, claude, T-038 failover measurements

- **Agent:** claude (subagent of the manager session)
- **Session length:** about 2 hours
- **Sprint:** 2
- **Branch(es):** `feat/T-038-failover-measurements`
- **PR(s):** see the pull request for WIL-70

## Done this session

- `scripts/bench/failover.py`: stdlib-only load and takeover measurement against the public API, with 429 handling and a `finally` block that restarts every stopped worker. 17 unit tests in `scripts/bench/test_failover.py`, run by a new step in the repo checks of CI.
- Load test on the public stack: 12 runs, concurrency 4, 12 succeeded in 8.5 s (85 runs a minute).
- Takeover test with the largest request (Kresna, 2000 members, 1000 steps): 4 attempts, 2 succeeded (52.1 s and 52.5 s, a GPU took over), 2 failed (about 164 s, the Homelab CPU took over). Stopped at 4 of 10 on purpose to protect the shared 30 an hour quota.
- `docs/benchmarks/failover.md` with method, tables, plain-language meaning, a demo script and a "do not show live if" list. Data in `docs/benchmarks/data/`.

## Decisions made or changed

- none (no ADR). Proposed to the manager: a fix in the claim rule so a requeued run does not go to the CPU worker while a GPU worker is online (delay measured from the requeue, not from `created_at`), or a smaller demo request.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- `python -m unittest discover -s scripts/bench`: 17 passed. No network in tests.
- `python scripts/docs/testing_evidence.py --check`: clean after regeneration.
- All three workers online in `GET /v1/workers` at the end.

## Blockers and open questions

- No claim of ten successful takeovers is made. A takeover by the CPU worker failed in 2 of 2 cases (hypothesis: the 120 s engine timeout; the error code was not read).
- The raster was not compared with an undisturbed run (the seed cannot be set in production).
- A 1000-member demo size was not measured.

## Proposals outside scope

- Fix the claim rule for requeued runs in `api/` (needs the maintainer's or manager's decision).

## Next three actions

1. [manager] Decide between the claim-rule fix and a smaller demo request.
2. [claude] After the decision, measure a 1000-member takeover at most three times.
3. [manager] Review and merge the PR for WIL-70.
