# ADR-0011: Deployment: Docker Compose and Caddy on one VM

- **Status:** Superseded by ADR-0018 (10 November 2026). It was never accepted.
- **Date:** 2026-11-08

## Context

The reglament requires the project to be published and available before and during the
tournament, with working access for judges. The maintainer can afford a small cloud VM.

## Decision (proposed)

- One small Linux VM runs, via Docker Compose: the FastAPI service, the static web build,
  PostgreSQL 16, and Caddy as the reverse proxy with automatic HTTPS.
- The CUDA worker is not on the VM during development (ADR-0010).
- Deployment runs from the `main` branch after a tagged release (`v*`). A manual approval
  step is required (GitHub environment protection), because the maintainer is the only
  operator.
- `docs/runbook.md` covers deploy, restart, backup and restore.

## Open questions for approval

- VM provider and region. Check data residency and latency for Bulgarian users.
- Domain name.

## Consequences

- Reproducible deploys, low operating cost, one place to look when something fails.
- A single VM is a single point of failure. Accepted for a tournament demo and recorded.

## Alternatives considered

- **Managed platform (Render, Fly.io, Railway).** Simpler, but the worker's GPU still
  needs a separate host, and vendor limits can surprise on judging day.
- **Kubernetes.** Far beyond the scope.
