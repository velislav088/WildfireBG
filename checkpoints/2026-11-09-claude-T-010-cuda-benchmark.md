# Checkpoint: 2026-11-09, claude, T-010 CUDA equivalence and benchmark

- **Agent:** claude
- **Session length:** part of one session
- **Sprint:** 2
- **Branch(es):** `feat/T-010-cuda-equivalence-benchmark`
- **PR(s):** T-010 PR (Linear WIL-35)

## Done this session

- Read CLAUDE.md, the latest checkpoint and `agents/shared/linear-workflow.md`. Took WIL-35 as the
  maintainer named it, set it In Progress, and wrote `agents/tasks/active/T-010-cuda-equivalence-benchmark.md`
  from the issue (criteria unchanged).
- Five equivalence scenarios in `sim/tests/gpu/test_cuda_engine.cpp` (`Cuda.Scenario*`, label
  `gpu`): flat, wind, slope, mixed fuel, Kresna tile. Seeds 11, 22, 33, 500 members, 400 steps.
  Maximum difference **0** in every scenario, with 0 cells differing.
- `sim/bench/run_benchmarks.py`: one command records the environment, times CPU and CUDA (median of
  5) and runs the scenarios, then prints the tables. Standard library only.
- `docs/model/benchmarks.md`: environment, speed table, equivalence table, memory note.
  `sim/README.md` points to it.

## Decisions made or changed

- None. Within the maintainer's scope: the benchmark was re-run with the new script, since there was
  budget, and the T-005 numbers are kept beside it as an independent earlier run.

## Contracts touched

- `docs/engine-interface.md`, `docs/api.md`, `config/spread_model.yaml`: none.

## Tests and checks

- `ctest --test-dir sim/build`: 61 of 61 passed (CPU only).
- `ctest --test-dir sim/build-cuda`: 76 of 76 passed on the RTX 5050, including the 5 scenarios.
- `python sim/bench/run_benchmarks.py --build sim/build-cuda`: 2 min 10 s. Speed-up 13.3×, 11.9×,
  13.4× and 9.8× (generated landscape at 6 and 0 m/s, then `synthetic-01` at 6 and 0 m/s), within
  about 5 % of the T-005 run.
- `scripts/check_spdx.sh`, `scripts/check_commits.sh`: passed.

## Blockers and open questions

- None. T-011 (WIL-36) was not started: it waits on M-09 (WIL-42), a maintainer decision.

## Proposals outside scope

- WIL-35's criterion "numbers appear unchanged in the report draft (T-022)" is met when T-022 copies
  `docs/model/benchmarks.md`. T-022 should cite that file.
- WIL-35 also mentions a CPU multi-threaded row. The CPU engine is single-threaded by design
  (ADR-0008), so the row is marked "not measured" with that reason. A multi-threaded CPU engine would be
  new work, not part of T-010.

## Linear updates for the maintainer

Done directly in Linear this session (the Linear MCP is connected):

- WIL-35: Todo → In Progress, then In Review with the PR link, then Done after merge with green CI.
- WIL-19 (T-005d): closed (Done) with a comment linking this PR.
- WIL-15 (T-005): closed (Done) with a comment linking #29, #33 and this PR.

## Next three actions

1. [maintainer] WIL-42 M-09: decide on validation, which unblocks [claude] WIL-36 T-011 (Kresna 2017).
2. [claude] next Linear Todo with label Claude and no open blocker (check Linear; T-011 stays blocked
   until WIL-42).
3. [claude or codex] T-022 report draft: copy the tables from `docs/model/benchmarks.md` unchanged.

## Notes for the next session

- The benchmark script needs a CUDA build with tests (`sim/build-cuda`). The Kresna scenario
  needs `data/landscapes/kresna`, otherwise it skips itself.
