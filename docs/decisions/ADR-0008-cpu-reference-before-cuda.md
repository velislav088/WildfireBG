# ADR-0008: CPU reference engine before CUDA

- **Status:** Accepted
- **Date:** 2026-11-08

## Context

The GPU kernels are the technical centre of the project, but debugging a parallel
stochastic kernel without a known-correct answer is slow and unreliable. The tournament
deadline leaves little room for debugging time.

## Decision

1. **Build the CPU reference engine first.** It implements the full model in plain C++17
   with a seeded RNG, and it is the specification the GPU must match.
2. **Build the CUDA engine second,** behind the same CLI and the same config.
3. **Equivalence tests** run the CPU and CUDA engines on the same request and seed. Output
   rasters must agree within a tolerance defined in `docs/model/spread-model.md`
   (exact match is not expected: floating-point ordering differs across devices).
4. **Determinism:** the CPU engine is bit-reproducible for a given seed, config and
   request. This is tested in CI.

## Consequences

- Day one produces a working demo with real output, before any GPU code exists.
- The CUDA work can be measured against a trusted baseline, which is also a strong
  part of the presentation (speed-up with verified results).
- Two code paths must stay in sync. The shared model logic lives in one header, with
  the CUDA kernel calling the same device functions where possible.

## Alternatives considered

- **CUDA first.** Faster to the "GPU" headline, but no reference for correctness.
- **Python prototype, then C++.** Adds a third implementation to keep consistent.
