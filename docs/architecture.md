# Architecture

Status: Accepted for Sprint 0. Decisions are recorded in `docs/decisions/`.

## Components

```
┌───────────────┐   HTTPS/JSON    ┌────────────────┐   CLI + files    ┌──────────────────┐
│  web (React)  │ ──────────────▶ │  api (FastAPI) │ ───────────────▶ │  sim (C++ engine)│
│  Leaflet map  │  docs/api.md    │  job routes    │  engine-interface│  CPU reference   │
│  i18n         │ ◀────────────── │  worker loop   │ ◀─────────────── │  CUDA (Sprint 1) │
└───────────────┘                 └───────┬────────┘                  └────────▲─────────┘
                                          │ SQL                                 │ reads
                                  ┌───────▼────────┐              config/spread_model.yaml
                                  │ PostgreSQL 16  │
                                  │ runs + queue   │
                                  └────────────────┘
```

## Data flow for one run

1. The user clicks a point and sets wind. `web` posts `POST /v1/runs`.
2. `api` validates the request, converts lat/lon to a cell, stores a `queued` run, and
   returns its id.
3. A worker in `api` claims the run (ADR-0009). It writes `request.json`, then runs the
   engine CLI with the landscape directory and an output directory.
4. The engine writes `burn_probability.tif` and `run_manifest.json`. The worker marks the
   run `succeeded`, or `failed` with the mapped error code.
5. `web` polls `GET /v1/runs/{id}` and displays `burn_probability.tif` as an overlay.

## Module boundaries

| Module | Owns | Must not |
|--------|------|----------|
| `sim` | Model logic, RNG, raster I/O, manifest | Know about HTTP, users or the database |
| `api` | Validation, queue, run lifecycle, file serving | Import engine code; change model parameters |
| `web` | UI, map, translation, polling | Call the engine; hold business rules |
| `config` | Model parameters | Contain code |

## Non-functional targets (MVP)

- A 512×512 grid with 500 members completes on the CPU reference in under 60 seconds on the
  maintainer's laptop. The CUDA target is a measured speed-up over that baseline, reported
  honestly.
- The API responds to status polls in under 100 ms at the 95th percentile on the VM.
- Every run is reproducible from its manifest.

## Security

See `SECURITY.md`. Summary: parameters only, never code; strict validation; hard limits;
rate limiting; no secrets in the repository.

## Deployment

See ADR-0011 (proposed) and `docs/runbook.md`.

## Open architecture questions

- Landscape selection beyond the synthetic tile (Kresna, Bulgarian tiles): data pipeline
  design in Sprint 1.
- Whether the worker runs as a separate process from the API (leaning yes, for the
  laptop-hosted worker). Decided in ADR-0010's follow-up.
