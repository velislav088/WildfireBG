# ADR-0015: Engine device policy and optional API device fields

- **Status:** Accepted
- **Date:** 2026-11-09
- **Approval:** WIL-29 pre-approves the two optional response fields. The maintainer
  confirmed in the implementation session that health reports configured policy.

## Context

The CLI now supports CPU and CUDA. The API must preserve CPU as the default, allow
strict CUDA operation and keep an auto-configured demo usable without a GPU.
Clients need the configured policy and the device actually used for a run.

## Decision

- `WILDFIRE_ENGINE_DEVICE` is cpu (default), cuda or auto. Explicit cuda never
  falls back. Auto attempts CUDA and retries CPU only when the structured engine
  error reports no CUDA device or an engine built without CUDA support.
- Both attempts share the configured engine timeout. Other errors retain the
  existing exit-code mapping and remain failures.
- Add optional `engine_device` (configured policy) to GET /v1/health and optional
  `device` (actual manifest value, cpu or cuda:<name>) to GET /v1/runs/{id}.
  Runs without an available device value omit the field. No schema migration.

## Consequences

Existing clients can ignore the additive fields. Health does not probe the GPU
or promise that a future CUDA run will succeed. Run metadata distinguishes an
auto fallback from CUDA success without exposing private engine diagnostics.
