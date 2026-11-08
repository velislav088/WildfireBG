# ADR-0004: Modular services and versioned contracts

- **Status:** Accepted
- **Date:** 2026-11-08

## Context

The maintainer wants to change parts of the system later (a different engine, a
different queue, a different frontend) without rewriting the rest. AI agents work
on separate modules in parallel, which requires clear boundaries.

## Decision

Four modules, each with one owner and talking to others only through a contract:

```
 web (React) --HTTP JSON (docs/api.md)--> api (FastAPI) --CLI + files (docs/engine-interface.md)--> sim (C++ engine)
                                             |                                                        |
                                             +--> PostgreSQL (run metadata, queue)                    +--> reads config/spread_model.yaml
```

- The **engine is a command-line program**. It reads a request file and a config,
  writes a raster and a manifest. The API never links engine code.
- The **API** talks to the engine only through the CLI and files. It never imports
  engine internals.
- The **web app** talks to the API only through HTTP JSON defined in `docs/api.md`.
- **Contracts are versioned.** Each request and output file carries `schema_version`.
  Breaking changes bump the major version and need an ADR.
- The **model parameters** live in `config/spread_model.yaml` and are read only by the
  engine. The API reads the config's version, never its values.

## Consequences

- The CPU engine and the CUDA engine are interchangeable behind the same CLI.
- The engine can be tested without the API, and the API can be tested with a fake
  engine. This keeps the parallel work of the two agents independent.
- A CLI boundary costs some speed (process start per job). Negligible compared with the
  simulation itself.

## Alternatives considered

- **Engine as a Python extension (pybind11).** Tighter coupling; harder to swap or test
  in isolation.
- **Engine as a long-running gRPC service.** Better throughput for many jobs, but more
  moving parts than a solo MVP needs. Can be revisited after the tournament.
