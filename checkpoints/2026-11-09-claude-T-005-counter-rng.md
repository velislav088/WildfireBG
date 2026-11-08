# Checkpoint: 2026-11-09, claude, T-005 step 1 counter-based RNG

- **Agent:** claude
- **Session length:** part of one session (T-005 step 1 of 2)
- **Sprint:** 1
- **Branch(es):** `feat/T-005-counter-rng`
- **PR(s):** step 1 PR (refs #23; the issue stays open until the CUDA engine merges)

## Done this session

- Read CLAUDE.md, the checkpoints, agents/*, SPRINT-QUEUE.md, ADR-0013 and the T-005 brief. No
  engine bug reported by Codex, so T-005 is next. `nvidia-smi` shows the RTX 5050 (8 GB, driver
  621.14), and `nvcc` is 13.5.
- ADR-0013 on the CPU: the draw for a neighbour test is
  `uniform53(mix64(derive_seed(S, k) XOR mix64(counter + 1)))`, with
  `counter = (step · cells + source) · 8 + neighbour`, as the ADR proposes, unchanged.
  Tests with p = 0 take no draw.
- Engine version 0.1.0 → 0.2.0. `docs/model/spread-model.md` "Randomness and reproducibility" rewritten.
- Tests: `CounterDraw.MatchesFixedValues` (values computed independently in Python),
  `DistinctTestsGetDistinctCounters`, `UniformityChiSquare` (10⁶ draws, 100 bins, χ² below the
  0.1 % critical value 148.2), `NoCorrelationBetweenAdjacentCounters` (adjacent counter, step and
  member, |r| < 0.005), `Ensemble.VisitOrderDoesNotChangeTheResult` (reverse visit order burns
  identical cells; a mutation that keys the draw on visit position makes it fail).

## Decisions made or changed

- None. ADR-0013 implemented as written.

## Contracts touched

- `docs/engine-interface.md`: none (clarification 6 already refers to ADR-0013).
- `docs/api.md`: none.
- `config/spread_model.yaml`: none.

## Tests and checks

- `ctest --test-dir sim/build`: 54 of 54 passed (Windows, MSVC 14.51).
- `scripts/check_spdx.sh`, `scripts/check_commits.sh`: passed.
- Benchmark, engine 0.2.0, model 0.2-provisional, 512×512, 500 members, 400 steps, median of 5,
  one thread, Ryzen 7 260: 3.98 s (wind 6 m/s), 5.81 s (calm).

## Blockers and open questions

- None.

## Proposals outside scope

- None.

## Next three actions

1. [claude] [T-005] Step 2: the CUDA engine (`--device cuda`), equivalence test and benchmark, on
   `feat/T-005-cuda-engine`.
2. [codex] [T-006] Engine outputs changed with 0.2.0 for the same seed. Any test that pins exact
   engine output values must be re-baselined. Contract and CLI are unchanged.
3. [claude] [T-008] After T-005.

## Notes for the next session

- Worktree `C:/Users/Gigabyte/Projects/WildfireBG-claude`. MSVC needs `vcvars64.bat` before cmake.
