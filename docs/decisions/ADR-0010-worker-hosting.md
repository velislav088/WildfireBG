# ADR-0010: Worker hosting: maintainer laptop first

- **Status:** Accepted. The "Judging window" clause is replaced by ADR-0018, section 9.
- **Date:** 2026-11-08

## Context

The simulation worker needs a CUDA GPU. The maintainer owns an NVIDIA GeForce RTX 5050
Laptop GPU (compute capability 12.0, sm_120) and a desktop with a GTX 1660 (Turing,
compute capability 7.5, sm_75). Renting a GPU costs money and adds setup.

## Decision

- **Development and early demos:** the worker runs on the maintainer's laptop. The public
  API and web app run on the VM. The worker connects outbound to PostgreSQL on the VM
  (or polls the API) and never accepts inbound connections.
- **Judging window:** a rented GPU is used only if the laptop proves unreliable during
  Sprint 1 or Sprint 2. The decision is revisited in a checkpoint at that point.
- **Recording:** a backup demo video is produced once the MVP works, so the demo does
  not depend on live hardware.

## Consequences

- Judging day risk is real while the laptop is the only worker. Mitigated by the backup
  video and by the rented-GPU option.
- The worker must be restartable and must reclaim expired leases (ADR-0009).

## Correction

Earlier planning mentioned a GTX 1660 worker with sm_61. The GTX 1660 is Turing (sm_75),
not Pascal (sm_61). The CUDA build targets sm_120 for the RTX 5050 and sm_75 for the
GTX 1660. CMake sets the architecture list from `WILDFIRE_CUDA_ARCHS`.

## Alternatives considered

- **Rented GPU from the start.** Reliable but costs money before the demo is proven.
- **Only CPU workers.** Not acceptable for a GPU project.
