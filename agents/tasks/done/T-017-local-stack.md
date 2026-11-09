# T-017: One-command local stack for the demo

- **Status:** Done (PR #37; main CI green from run 42544469156)
- **Owner:** agent:codex
- **Sprint:** 0
- **Depends on:** none; T-006 is merged for the real browser check
- **Linear issue:** WIL-21
- **Related ADRs:** ADR-0003, ADR-0009
- **Branch:** `feat/T-017-local-stack`

## Goal

The maintainer can start the whole system on the Gigabyte A16 laptop (Windows 11)
with one documented command, and open the app in a browser. The API needs
PostgreSQL, a worker and the engine binary, and the web app needs the API.

## Scope

**In scope**

- Scripts under scripts/dev/ (PowerShell for Windows, shell for Linux) that start
  PostgreSQL 16, apply migrations, start API/worker and the web dev server. Stop
  and reset commands too.
- Choose the PostgreSQL route that works on the laptop: Docker if Docker Desktop
  is available, otherwise portable/native PostgreSQL. Document prerequisites and
  what was verified. If Docker is unavailable, say so and use the other route.
- A short docs/runbook.md section "Run the demo locally": prerequisites, command,
  URL, health check and reset.

**Out of scope**

- Production deployment (T-014), contract changes, engine/model changes.

## Acceptance criteria

- [x] From a clean clone on Windows, following only the runbook, the stack starts and the web app loads.
- [x] GET /v1/health reports ok for the database and the engine binary.
- [x] With T-006 merged, a run from the browser ends with an overlay on the map, using the built CPU engine and the 512 x 512 synthetic landscape.
- [x] The commands print clear errors when a prerequisite is missing (engine binary not built, port in use, database not reachable).
- [x] Stop and reset leave no stray processes and no leftover data unless asked.
- [x] CI is green.

## How to test

Follow docs/runbook.md from a clean checkout. Run the script unit tests via
`cd api; ruff check .; pytest -q`, plus `ruff check ../scripts/dev`.
Verify a real CPU browser run using the generated 512x512 landscape, then verify
owned processes are gone and runtime data is removed after stop/reset.

## Notes for the agent

- Issue WIL-21 is the authoritative scope and acceptance criteria. No blockers.
- Build the CPU engine with CMake; generate synthetic data with T-004's script,
  seed 7, size 512. Never edit sim/, config/ or contracts.
- Docker client is installed, but Docker Desktop's Linux daemon is unavailable on
  this laptop. Portable PostgreSQL 16 is available and was verified previously.
- Evidence: `checkpoints/2026-11-09-codex-T-017-local-stack.md`.
- Main CI currently queues its GPU job without a runner. WIL-63 records that
  separate finding; this issue stays In Review after merge until main CI is green.

## Done when

Definition of done holds; PR names WIL-21, main CI is green and Linear is Done.
