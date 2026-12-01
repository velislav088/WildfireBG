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

Decided in ADR-0018/0019, amended by ADR-0022 and the 12 November domain correction;
the operational map is `docs/deploy-handoff.md`.

- The homelab runs an isolated Docker Compose project: Caddy, API, PostgreSQL 16 and a CPU
  worker. Before a domain exists, Caddy is reachable on its tailnet address only. Public
  access is enabled through an optional Cloudflare Tunnel, terminating HTTPS at the edge.
- The worker is a separate process from the API. GPU workers run on the maintainer's laptop
  (RTX 5050) and homelab (GTX 1660) and reach PostgreSQL over a private tailnet.
- Run outputs are stored in PostgreSQL, so any worker can finish a run and the API can serve it.
  Step 4 of the data flow above changes accordingly when T-045 is merged: the worker stores the
  two files and marks the run `succeeded` in one transaction.

```text
Browser -- HTTPS --> Cloudflare -- outbound tunnel --> cloudflared --> Caddy :80
                                                                     | /v1/*
Tailnet browser --> tailnet-only Caddy port --> static web             v
                                                                   API
                                                                    | SQL
Laptop GPU worker -- tailnet-only PostgreSQL port --> PostgreSQL <--- CPU worker
Homelab native GPU worker --------------------------> PostgreSQL
```

PostgreSQL is unpublished unless a tailnet IPv4 is configured; no service binds a public/LAN
host interface. The localhost quick start binds Caddy to loopback. Each application service
waits for successful migrations and verified landscape initialization. The Compose subnet and
proxy addresses are configurable to avoid the host's unrelated networks. Remote workers are
separate follow-up tasks. Moving to a VM later uses the same configuration files.

## Open architecture questions

None. The two earlier questions are closed: the Kresna tile is served (T-008, T-013), and the
worker is a separate process (ADR-0018).
