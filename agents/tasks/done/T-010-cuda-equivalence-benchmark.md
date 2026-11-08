# T-010: CUDA equivalence test and recorded benchmark

- **Status:** Done (see PR)
- **Owner:** agent:claude
- **Sprint:** 2
- **Depends on:** T-005 (merged, #29 and #33), T-008 (merged, #34)
- **Linear issue:** WIL-35 (closes WIL-19 T-005d and WIL-15 T-005 when the README and benchmark are in)
- **Related ADRs:** ADR-0008, ADR-0013
- **Branch:** `feat/T-010-cuda-equivalence-benchmark`

Written from Linear WIL-35. The acceptance criteria below are the issue's, unchanged. The maintainer
scoped the work on 9 November 2026 to what T-005 and T-008 did not already deliver.

## Goal

Turn the CUDA work into evidence the jury can read: a repeatable test that CUDA matches the CPU
reference, and a recorded benchmark with the hardware and parameters stated.

## Scope

**In scope**

- Equivalence test over at least 5 scenarios (flat, wind, slope, mixed fuel, and the Kresna tile from
  T-008), each with fixed seeds, reporting the maximum absolute difference in burn probability per scenario.
- Benchmark 512 × 512 cells, 500 members, on the RTX 5050 laptop (sm_120). Use the T-005 numbers
  (`checkpoints/2026-11-09-claude-T-005-cuda-engine.md`); re-run only if there is budget. The GTX 1660
  desktop (sm_75) only if reachable.
- A script that reproduces the benchmark table with one command.
- `docs/model/benchmarks.md`, and `sim/README.md` updated to point to it.

**Out of scope**

- New kernels or optimisation (T-005), API changes, T-011 validation (waits on M-09, WIL-42).
- A multi-threaded CPU engine. The CPU reference is single-threaded; the benchmark says so.

## Acceptance criteria (WIL-35)

- [ ] Every scenario's maximum difference is 0.01 or lower, or the exception is explained and the maintainer is told.
- [ ] The benchmark table states GPU, driver, CUDA version, compiler flags, grid, members, steps and the speedup.
- [ ] A script reproduces the table with one command.
- [ ] The numbers appear unchanged in the report draft (T-022). (Satisfied when T-022 copies them.)
- [ ] CI is green.

## How to test

```
cmake -S sim -B sim/build-cuda -DWILDFIRE_ENABLE_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES="75;120" -DCMAKE_BUILD_TYPE=Release
cmake --build sim/build-cuda --parallel
ctest --test-dir sim/build-cuda -L gpu --output-on-failure
python sim/bench/run_benchmarks.py --build sim/build-cuda
```

## Notes for the agent

- The Kresna scenario needs `data/landscapes/kresna` (built by `scripts/data/make_bulgaria_landscape.py`).
  The test skips it with a message when the tile is missing.
- On completion: close WIL-19 and WIL-15 in Linear with a comment linking the PR.
