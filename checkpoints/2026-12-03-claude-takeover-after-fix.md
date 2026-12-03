# Checkpoint: 2026-12-03, claude, takeover measured after the claim-delay fix

- **Agent:** claude
- **Session length:** about 1 hour
- **Sprint:** 2
- **Branch(es):** `docs/T-038-takeover-after-fix`
- **PR(s):** opened this session (WIL-70)

## Done this session

- Recorded the takeover series of 3 December 2026 (15:48 UTC), after PR #189 was deployed and both GPU workers restarted: Kresna, 2000 members, 1000 steps, 4 attempts. 4 of 4 finished on the other GPU worker, `takeover_s` min 52.393, median 52.642, mean 52.683, max 53.054; the CPU worker took no run; workers restored in 16 to 22 s.
- `docs/benchmarks/failover.md` now states both series, the fix, the known limits and that no claim of ten successful takeovers is made (6 GPU takeovers in total, counted from the data). Data in `docs/benchmarks/data/failover-takeover-after-fix.json` and `.csv`.
- Updated outdated statements in `docs/security.md`, `docs/submission/readiness.md`, `docs/presentation/numbers.bg.md`, `docs/presentation/qa.bg.md` and the T-038 row of `docs/testing.md` (generated from `scripts/docs/testing_evidence.py`).

## Decisions made or changed

- none

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- Docs checks: see the PR (testing evidence check, SPDX, commit check).

## Blockers and open questions

- The case where no GPU worker is free and the CPU takes the run was not measured.

## Proposals outside scope

- none

## Next three actions

1. [claude] [WIL-70 T-038] Close the issue after merge.
2. [maintainer] [WIL-135 M-26] A restart test and a hotspot test with an agent.
3. [claude] Keep live failover off the stage; show the recorded data.
