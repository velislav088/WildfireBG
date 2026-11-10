# T-051: Arrival-time output in the engine (ADR-0021, CPU and CUDA)

- **Status:** In progress: contract accepted in PR #115; implementation prepared and CPU-tested. GPU runtime validation and CUDA benchmarks deferred by the maintainer; do not mark Done or merge the engine PR yet.
- **Owner:** agent:codex (targeted engine-lane takeover requested by the maintainer; Claude reviews the handoff next session)
- **Sprint:** 1
- **Depends on:** none
- **Linear issue:** WIL-89
- **Related ADRs:** ADR-0021 (accepted in PR #115), ADR-0008, ADR-0012, ADR-0013
- **Implementation PR:** #120 (draft, awaiting the deferred GPU gates)
- **Branches:** `docs/T-051-arrival-time-adr` (step 1), `feat/T-051-arrival-time-output` (step 2)

## Goal

The engine also reports **when** each cell burns, so the web app can animate the spread. Decision
M-16 was taken on 10 November 2026: go, with date gates. The engine writes a second raster with
the mean step at which each cell ignited.

## Date gates (from M-16)

1. **13 November:** the ADR and contract PR (step 1) is open. The maintainer approves the
   contract text on the PR.
2. **20 November:** this task is merged. If it is not, T-051, T-052 and T-053 are cancelled and
   the animation is named as future work in the report.
3. **27 November:** T-052 and T-053 are merged, or cancelled.

A missed gate is not a failure of the project. Say so in the checkpoint and stop the work.

## Scope

**In scope**

- **Step 1, its own PR, no code:** `docs/decisions/ADR-0021-arrival-time-output.md`, the additive
  change to `docs/engine-interface.md`, the index line in `docs/decisions/README.md`.
- **Step 2, after approval:** `sim/` (CPU reference and CUDA), engine tests,
  `docs/model/spread-model.md`, `sim/README.md`, the benchmark note in `docs/model/benchmarks.md`.

**Out of scope**

- `api/` (T-052) and `web/` (T-053).
- Any change to `burn_probability.tif`, to the random draws, or to `config/spread_model.yaml`.

## Acceptance criteria

- [x] ADR-0021 is accepted and `docs/engine-interface.md` describes the new output as an additive, optional part of contract v1: a consumer that ignores it keeps working, and `schema_version` stays 1.
- [ ] The output is a float32 raster on the landscape grid, named in the ADR (proposed: `arrival_time_mean.tif`). A cell's value is the mean step at which it ignited, over the ensemble members in which it burned. Cells that burned in no member hold a no-data value stated in the contract. The ignition cell is 0.
- [ ] `burn_probability.tif` is byte-identical to the output of the current engine for the same request, on CPU and on CUDA. A test compares against a recorded checksum.
- [ ] Determinism: the same request and seed give a byte-identical arrival raster on the same device. Tested.
- [ ] CPU and CUDA agree on the arrival raster within the tolerance stated in the ADR, in the existing equivalence scenarios. Tested with the `gpu` label.
- [ ] `run_manifest.json` lists the new file. The manifest change is additive.
- [ ] The cost is measured: the benchmark of `docs/model/benchmarks.md` is re-run and the new CPU and CUDA times are recorded next to the old ones.
- [ ] `ctest` passes on CPU. The GPU tests pass on the maintainer's runner on `main`. CI is green.

## How to test

```
cmake -S sim -B sim/build -DCMAKE_BUILD_TYPE=Release && cmake --build sim/build --parallel
ctest --test-dir sim/build --output-on-failure
# on the laptop, with the GPU visible:
cmake -S sim -B sim/build-cuda -G Ninja -DCMAKE_BUILD_TYPE=Release -DWILDFIRE_ENABLE_CUDA=ON
cmake --build sim/build-cuda --parallel
ctest --test-dir sim/build-cuda -L gpu --output-on-failure --no-tests=error
python sim/bench/run_benchmarks.py --build sim/build-cuda
```

## Notes for the agent

- **What the ADR must decide.** The file name; the no-data value; the unit (steps, with the note
  that a step has no calibrated duration); whether the file is always written or requested by an
  optional request field; the CPU and CUDA tolerance; the manifest entry. Read the compatibility
  rules of `docs/engine-interface.md` first: requests reject unknown fields, manifests ignore
  them. "Always written" needs no request change, but check what v1 says about the contents of
  `--out`.
- **Design guidance, not a contract.** Accumulate per cell the sum of ignition steps as an
  integer, next to the existing burn count; mean = sum / count at the end. Integer sums make CPU
  and CUDA agree exactly before the final division, so the tolerance can be tight.
- **Do not disturb the draws.** The counter-based draws (ADR-0013) depend on seed, member, step
  and cell. Recording the step must not add or reorder a draw. The byte-identity test on
  `burn_probability.tif` is the guard.
- **One model header.** The step rule lives in one header shared by CPU and CUDA
  (`agents/claude/role.md`). Add the recording there, not twice.
- **GPU runner.** Step 2 changes `sim/`, so its merge starts the GPU job on the laptop. Check
  that the runner is online before merging (`docs/runbook.md`, "GPU tests in CI"). If the laptop
  is off, ask the maintainer; do not merge into a queued job.
- **Handoff.** T-052 needs the file name, the no-data value and a fixture. Put a small arrival
  raster next to the existing fixtures in `sim/tests/fixtures/` and name its path in the
  checkpoint.

## Done when

Implementation and validation evidence: `checkpoints/2026-11-10-codex-T-051-arrival-implementation.md`.
CPU tests pass (69/69), CPU probability bytes are unchanged, and CUDA compiles for both target
architectures. The committed T-052 fixture and its reproduction are in `sim/tests/fixtures/`.
These checks do not replace GPU execution, same-device old/new CUDA byte comparison or the
before/after CUDA benchmark. Those remain required before merge and final Linear completion.

Definition of done holds, the criteria above are met, and the checkpoint tells Codex the file
name, the no-data value and the fixture path for T-052.
