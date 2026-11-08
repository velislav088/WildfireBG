# T-005: CUDA engine matching the CPU reference

- **Status:** Done (PRs #29 and this one)
- **Owner:** agent:claude
- **Sprint:** 1
- **Depends on:** T-001 merged (done), T-004 merged (done)
- **GitHub issue:** #23
- **Related ADRs:** ADR-0003, ADR-0008, ADR-0010, ADR-0013 (new, accepted)
- **Branch:** `feat/T-005-cuda-engine`

## Priority rule

Any engine bug that blocks Codex from reaching the end-to-end CPU prototype (T-006, T-007) comes before this
task. If Codex reports one in a checkpoint or an issue, fix it first.

## Goal

A CUDA implementation of the spread model that produces the same `burn_probability` as the CPU reference
within `|p_cpu - p_gpu| <= 0.01` in every cell, and runs a 512 x 512, 500-member ensemble measurably faster
than the CPU. The CPU engine stays the reference and the default.

## Scope

**In scope**

- Step 1, the CPU change from ADR-0013: replace the sequential stream with the counter-based draw. Bump the
  engine version, re-baseline the determinism tests and fixed-value tests, and rewrite the "Randomness and
  reproducibility" section of `docs/model/spread-model.md`. Merge this as its own PR first, with CI green, so
  the CPU lane stays stable for Codex.
- Step 2, the CUDA engine in `sim/`: CUDA kernels, built only when `WILDFIRE_ENABLE_CUDA=ON`; the model
  functions in `model.hpp` reused through the existing `WILDFIRE_HD` macros, not copied.
- A `--device {cpu,cuda}` option on `wildfire-sim run` (default `cpu`). Document it in
  `docs/engine-interface.md`. **The maintainer pre-approves this one contract addition** (an optional flag is
  a minor change). `run_manifest.json` already has a `device` field: use `cuda:<device name>`.
- Exit codes for CUDA problems stay inside the existing set: no device or a CUDA runtime failure is exit 5 with
  a clear `error` string. A request for `--device cuda` on a machine without CUDA must fail cleanly, not crash.
- Tests, a CPU-versus-CUDA equivalence test, and a benchmark.

**Out of scope**

- Any change to `api/` or `web/`. Codex adds the device choice to the API later, if at all.
- Changing model parameters, the config schema, or any other part of the contracts.
- Multi-GPU, and optimisations beyond what the acceptance criteria need.

## Acceptance criteria

- [x] ADR-0013 is implemented on the CPU: the draw is a pure function of (seed, member, step, source cell,
  neighbour). A test asserts that the draw for a given test is the same whatever the loop order. A
  statistical check (uniformity, and no correlation between adjacent counters) is in the test suite.
- [x] CPU determinism still holds: two runs with the same inputs give byte-identical `burn_probability.tif`.
- [x] `WILDFIRE_ENABLE_CUDA=OFF` (the default) builds and tests exactly as before, with no CUDA toolkit installed.
  Hosted CI stays CPU-only.
- [x] With `WILDFIRE_ENABLE_CUDA=ON`, the engine builds for `sm_120` (RTX 5050) and `sm_75` (GTX 1660), set through
  `CMAKE_CUDA_ARCHITECTURES`. Build with `--fmad=false` and without fast-math, so the CUDA probability maths follows
  the CPU formulae. Run on the RTX 5050. The `sm_75` build is checked by compiling only, until it can be run on
  the GTX 1660 desktop.
- [x] Equivalence: for the 64 x 64 fixture and the 512 x 512 synthetic landscape, at least three seeds, wind 0 and
  6 m/s, 500 members, the maximum cell difference between CPU and CUDA is at most 0.01. The test prints the maximum
  difference and the number of cells that differ at all.
- [x] CUDA is deterministic: two runs with the same inputs give identical output.
- [x] Tests that need a GPU carry the CTest label `gpu` and report as skipped, not failed, when no CUDA device is
  present.
- [x] Memory is bounded: members are processed in batches sized from the free device memory, so a 2000-member run
  on a 2048 x 2048 landscape does not fail with an allocation error on an 8 GB card. A test or a documented
  measurement shows it.
- [x] Benchmark recorded in `sim/README.md`: 512 x 512, 500 members, 400 steps, median of 5 runs, CPU (one thread)
  and CUDA on the RTX 5050, with the measured speed-up. Target: 5 times or more. If it is lower, say so, with a
  profile of where the time goes. Do not tune silently.
- [x] All engine tests pass, including the GPU ones on the RTX 5050. CI is green.

## How to test

```
cmake -S sim -B sim/build-cuda -DWILDFIRE_ENABLE_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES="75;120" -DCMAKE_BUILD_TYPE=Release
cmake --build sim/build-cuda --parallel
ctest --test-dir sim/build-cuda -L gpu --output-on-failure
```

## Notes for the agent

- **Machine.** Run this task on the Gigabyte A16 laptop, which has an RTX 5050 (compute capability 12.0) as well
  as the Radeon 780M integrated GPU. CUDA Toolkit 13.5 and Visual Studio 2026 (MSVC 19.51) are installed there.
  If a tool in the session only reports the Radeon, check `nvidia-smi` and `nvcc --version` from a shell. If the
  GPU still cannot be reached, stop and tell the maintainer. Do not write CUDA code you cannot run.
- Parallelise over (member, burning cell) pairs, not one thread per member. Ignition in a step is a union of
  independent tests, so writes to the same target cell may race harmlessly (set a flag).
- Keep per-member state compact (burned and burning flags, a countdown byte). Count `burned` per cell across the
  batch with integer adds, so results do not depend on thread order.
- The grid is 512 x 512 for the demo, but the engine allows up to 2048 x 2048.
- The self-hosted CI runner (label `gpu-sm120`) is not registered yet. Registering it is the maintainer's job and
  does not block this task. Mention in the checkpoint what remains to be done for it.
