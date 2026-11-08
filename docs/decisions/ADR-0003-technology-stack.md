# ADR-0003: Technology stack

- **Status:** Accepted
- **Date:** 2026-11-08

## Context

The project needs a GPU simulation engine, a job API, a map frontend and reproducible
deployment, buildable by one developer in about four weeks. The maintainer is strongest
in React and has no preference for ASP.NET (it is explicitly avoided).

## Decision

| Layer | Choice | Reason |
|-------|--------|--------|
| Engine | C++17, CMake, CUDA 13.x (sm_120 and sm_75 targets) | Direct kernel control; CPU reference shares the code path |
| Engine tests | GoogleTest, CTest | Standard for C++ |
| API | Python 3.12, FastAPI, Pydantic v2 | Typed contracts and generated OpenAPI docs, quick to build |
| API tests | pytest, httpx, ruff | Standard |
| Database | PostgreSQL 16 | Run metadata and the job queue ([ADR-0009](ADR-0009-postgres-job-queue.md)) |
| Geo I/O | rasterio, numpy, GDAL | Raster read and write for DEM, land cover and outputs |
| Frontend | React 18, Vite, TypeScript, Leaflet, react-i18next | Maintainer's comfort zone; Leaflet suits map overlays; i18n from the start |
| Frontend tests | Vitest, Testing Library, Playwright | Unit and end-to-end |
| Containers | Docker, Docker Compose | Reproducible local and VM runs |
| Reverse proxy | Caddy | Automatic HTTPS with minimal config ([ADR-0011](ADR-0011-deployment-compose-caddy-vm.md)) |
| CI/CD | GitHub Actions | Free, integrated with the repository |
| Docs | Markdown in the repository | Readable by judges, maintainers and agents |

Specific versions are pinned in lockfiles (`api/`, `web/`) and in CMake (`sim/`).

## Consequences

- One language per layer, with explicit contracts between them. The engine is C++;
  everything else is Python or TypeScript.
- The engine's GPU path depends on the CUDA toolkit, so CI runs GPU tests on a
  self-hosted runner ([ADR-0010](ADR-0010-worker-hosting.md)).

## Alternatives considered

- **ASP.NET.** Rejected by the maintainer's preference.
- **Python-only engine (CuPy or Numba).** Easier, but weaker kernel control and a
  weaker CUDA story for the defence.
- **Django.** Heavier than needed for a small job API.
- **Redis or RabbitMQ for jobs.** Adds a service. See ADR-0009.
