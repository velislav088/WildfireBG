# Arrival-time output implementation plan

> For agentic workers: use superpowers:subagent-driven-development to execute this cohesive engine task and request an independent review before pushing.

**Goal:** Implement the approved ADR-0021 arrival raster on CPU and CUDA without changing probability bytes or random draws.
**Architecture:** Record each cell's first ignition step once per member, aggregate uint64 sums beside existing counts, and convert to float32 only for output. CPU records after ignition deduplication; CUDA records only on the winning atomic claim. Shared mean conversion and existing GeoTIFF writer serve both devices.
**Tech stack:** Existing C++17/CUDA, CMake/Ninja, GoogleTest and Python benchmark scripts.
**Spec:** `docs/decisions/ADR-0021-arrival-time-output.md` and `agents/tasks/done/T-051-arrival-time-output.md` (completed brief).

## Constraints

- Always write `arrival_time_mean.tif`; no request change; manifest schema_version remains 1.
- Initial ignition 0; never burned -1; mean over burned members only, in simulation steps.
- uint64 sums, double division, float32 output. Preserve probability bytes and counter-based draws.
- API and web excluded. GPU hardware evidence must be real; keep Linear In Progress until verified.

## Task 1: Engine implementation and regression evidence

- [x] Configure an unchanged Release CPU build and run its complete CTest suite. Capture probability TIFF checksums and CPU benchmark baseline before edits. Use a separate old CUDA build when hardware permits.
- [x] Add failing tests for hand-computed arrival steps, never-burned cells, repeated ignitions, cutoff, conditional ensemble mean, raster metadata, manifest outputs and byte determinism. Preserve an independently recorded old probability checksum.
- [x] Modify `sim/include/wildfire/engine.hpp`, `sim/src/engine_cpu.cpp`, `sim/src/engine_cuda.cu` and `sim/src/cli.cpp`. Keep aggregate counts unchanged and avoid per-member CUDA atomics racing on step records; include new device arrays in batch memory accounting.
- [x] Extend existing CPU/CUDA equivalence scenarios in `sim/tests/gpu/` to compare sums/means, print excluded and compared cell counts, and reject vacuous comparisons. Preserve CUDA probability baseline coverage independently of CPU/CUDA agreement.
- [x] Run full CPU tests and compile CUDA.
- [x] Run GPU tests, capture an old-CUDA probability baseline, and measure CUDA before/after benchmarks. See the GPU-validation checkpoint for 85 passing tests, unchanged bytes and all four timing pairs. Final merged-main CI remains required before Done.
- [x] Provide a small arrival fixture and document its generation and handoff in `sim/tests/fixtures/`, `sim/README.md`, `docs/model/spread-model.md`, `docs/model/benchmarks.md`, and a session checkpoint. Record CPU before/after benchmark values and hardware/parameters.
- [x] Request independent review; fix actionable findings, rerun relevant checks, commit and open the separate implementation PR (#120, draft). Record approval and partial completion on Linear; keep WIL-89 In Progress pending remaining evidence.

## Review focus

- A cell reached by several neighbours must contribute only once per member.
- A cell still burning at the cutoff still counts as having ignited.
- Never-burned cells must not divide by zero or become a physical arrival time.
- Additional CUDA memory must not invalidate batch sizing or change draw identities.
- Engine test doubles and malformed results must preserve CLI error mapping while emitting complete outputs.
