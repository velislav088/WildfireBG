# T-019: GPU device selection in the API adapter with CPU fallback

- **Status:** Done (PR #44, main CI run 42549988411)
- **Owner:** agent:codex, finished by agent:claude under the maintainer's authorisation (Codex out of usage)
- **Sprint:** 1
- **Depends on:** T-005b and T-006 (both Done)
- **Linear issue:** WIL-29
- **Related ADRs:** ADR-0010, ADR-0015
- **Branch:** `feat/T-019-engine-device-policy` (rebased from Codex's unpushed `feat/T-019-engine-device`)

## Goal

The GPU engine is used through the web app, and the demo still works when no GPU
is available.

## Scope

**In scope**

- Configuration `WILDFIRE_ENGINE_DEVICE` with values `cpu` (default), `cuda`, `auto`.
  The adapter passes `--device` to `wildfire-sim`.
- `auto` tries CUDA and falls back to the CPU with a logged warning if the engine
  reports no device. `cuda` never falls back: it fails the run with `engine_error`.
- Surface the device used: the run's `device` field (from `run_manifest.json`) in
  GET /v1/runs/{id}, and `engine_device` in GET /v1/health.
- The maintainer pre-approves these two additive optional fields in docs/api.md.
- Add .env.example entries and a runbook note.

**Out of scope**

- Any engine change and deployment of the GPU worker (T-014).

## Acceptance criteria

- [x] With `WILDFIRE_ENGINE_DEVICE=cpu` behaviour is unchanged.
- [x] With `cuda` the adapter passes `--device cuda` and the run reports `cuda:<name>`. Verified on the RTX 5050 laptop.
- [x] With `auto` and a stub engine that reports no device, the run falls back to the CPU and succeeds, and a warning is logged.
- [x] docs/api.md documents the two optional fields. The contract test passes.
- [x] Unit tests cover the three modes with stub executables. CI is green.

## How to test

API Ruff and pytest, including cross-platform Python stub executables. An opt-in
real CUDA HTTP/browser check uses the laptop RTX 5050 and a separately built CUDA
engine; unit tests require neither GPU nor real engine.

## Notes for the agent

- Health `engine_device` reports the configured policy (cpu/cuda/auto); the
  maintainer confirmed this in the session. Run `device` is actual manifest data.
- Exit mapping stays unchanged: CUDA failure is exit 5 / engine_error.
- Only the engine's structured unavailable-device responses permit auto fallback.
  Other CUDA failures and timeouts remain failures. A retry shares the run timeout.
- Done requires green main CI (the GPU job is gated by `GPU_RUNNER_ENABLED`, WIL-63).
- Evidence: `docs/demo/README.md` ("Device selection") and the session checkpoint.

## Done when

Definition of done holds; merged PR names WIL-29 and main CI is green.
