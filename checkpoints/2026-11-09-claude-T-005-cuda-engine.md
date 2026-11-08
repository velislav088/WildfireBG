# Checkpoint: 2026-11-09, claude, T-005 CUDA engine

- **Agent:** claude
- **Session length:** one session (T-005 steps 1 and 2)
- **Sprint:** 1
- **Branch(es):** `feat/T-005-counter-rng` (merged), `feat/T-005-cuda-engine`
- **PR(s):** #29 (step 1, merged), step 2 PR (closes #23)

## Done this session

- Step 1 (PR #29, merged): ADR-0013 counter-based draws on the CPU, engine 0.2.0. See
  `2026-11-09-claude-T-005-counter-rng.md`.
- Step 2: `src/engine_cuda.cu`. One thread per (member, burning cell). One 32-bit state word
  per cell and member, plus two frontier lists. Ignition by `atomicCAS`, integer burn counts,
  batches sized from free device memory. It uses the same `model.hpp` functions (via `WILDFIRE_HD`)
  and the same host tables (`src/precompute.hpp`, shared with the CPU) as the CPU engine.
- `--device cpu|cuda` on `wildfire-sim run` (default `cpu`). Documented in
  `docs/engine-interface.md` (pre-approved addition). The manifest records `cuda:<device name>`.
  If CUDA is unavailable, the run fails with exit 5 and a `cuda: ...` message.
- `WILDFIRE_ENABLE_CUDA` (default OFF). Without it the CPU build is unchanged and uses a stub.
  With it: `sm_75;120`, `--fmad=false`, no fast-math. Strict C++ warnings no longer reach nvcc.
- GPU tests (`sim/tests/gpu`, CTest label `gpu`, each skips itself without a device).
- `wildfire-bench` takes a device and an optional landscape directory.

## Decisions made or changed

- None beyond the pre-approved `--device` flag. ADR-0013's draw construction is used unchanged.

## Contracts touched

- `docs/engine-interface.md`: added the optional `--device cpu|cuda` flag (pre-approved in the brief).
- `docs/api.md`: none.
- `config/spread_model.yaml`: none.

## Tests and checks

- Default build (CUDA OFF): `ctest --test-dir sim/build`: 60 of 60 passed. `-L gpu` finds no tests.
- CUDA build: `ctest --test-dir sim/build-cuda`: 70 of 70 passed, including 11 `gpu` tests on the
  NVIDIA GeForce RTX 5050 Laptop GPU (driver 621.14, CUDA 13.5).
- Equivalence: 500 members, seeds 42, 7 and 2026, wind 0 and 6 m/s, on `landscape_small` and
  `synthetic-01`: max |p_cpu − p_gpu| = 0, 0 cells differing, in all 12 runs. A deliberate 5 %
  change to the device wind factor made the test fail (differences 0.16 to 0.23), so the test can fail.
- Memory: 2048 × 2048, 2000 members on the 8 GB card: completes in 18 batches.
- `cuobjdump --list-elf`: `sm_75` and `sm_120` cubins present. `sm_75` was compiled but not run (no
  GTX 1660 here).
- Benchmark, 512 × 512, 500 members, 400 steps, median of 5, full CLI pipeline: CPU (one thread)
  versus CUDA 4.69 s / 0.360 s (13.0×) and 3.31 s / 0.268 s (12.4×) on the generated landscape, and
  5.14 s / 0.381 s (13.5×) and 2.10 s / 0.193 s (10.8×) on `synthetic-01`, at 6 and 0 m/s wind. Target 5×: met.
- `scripts/check_spdx.sh`, `scripts/check_commits.sh`: passed.

## Blockers and open questions

- None for T-005.

## Proposals outside scope

- Self-hosted GPU runner (`gpu-sm120`, maintainer). The CI `gpu` job runs
  `cmake ... -DWILDFIRE_ENABLE_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=120` and `ctest -L gpu`. On this
  Windows laptop the runner needs: the MSVC environment (`vcvars64.bat`) in the job, CMake and
  Ninja on `PATH`, CUDA 13.5, and Python 3 with numpy (the `gpu_generate_synthetic_01` fixture).
  The job's `run:` lines use `&&`, which works in PowerShell 7 and bash.
- Run the `sm_75` build on the GTX 1660 desktop once to confirm it, as the brief asks.
- The API could expose `--device` later (Codex, if wanted).

## Next three actions

1. [claude] [T-008] Bulgaria landscape pipeline (issue #24), next in SPRINT-QUEUE.md for Claude.
2. [maintainer] Register the `gpu-sm120` self-hosted runner (see the proposal above).
3. [codex] [T-006] The engine can now run `--device cuda` on this laptop. The CPU stays the default.

## Notes for the next session

- Worktree `C:/Users/Gigabyte/Projects/WildfireBG-claude`. CUDA build tree `sim/build-cuda`
  (ignored). Configure with `-DPython3_EXECUTABLE=<python with numpy>`.
- MSVC needs `vcvars64.bat` before cmake. On Windows, write files from Python with `encoding="utf-8"`.
