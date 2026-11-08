# T-006: Real engine adapter

- **Status:** In review (real CPU and browser checks pass; CI pending)
- **Owner:** agent:codex
- **Sprint:** 1 (prototype critical path)
- **Depends on:** T-001 merged (engine binary), T-002 merged (API skeleton), T-004 merged (synthetic landscape)
- **GitHub issue:** #13
- **Related ADRs:** ADR-0004, ADR-0009
- **Branch:** `feat/T-006-real-engine-adapter`

## Goal

Replace the fake engine with a real adapter that runs `wildfire-sim` as a subprocess, so a run
submitted to the API produces a real `burn_probability.tif` on the CPU. After this task, the
API can run a simulation end to end without the web app.

## Scope

**In scope**

- `api/` only: `SubprocessEngine` implementing the existing engine adapter interface; writing
  `request.json` exactly as `docs/engine-interface.md` defines it; the landscape registry that
  reads each landscape's `manifest.json`; real lat/lon to row/col conversion from that manifest;
  exit-code mapping; a timeout; configuration from `WILDFIRE_ENGINE_BIN`, `WILDFIRE_LANDSCAPES_DIR`
  and `WILDFIRE_RUNS_DIR` (add to `.env.example`).
- Tests, and the section in `api/README.md` on running the engine locally.

**Out of scope**

- CUDA, deployment files, any `web/` change, any change to `sim/`.
- Changing `docs/api.md` or `docs/engine-interface.md`. If a field is missing, propose it in the checkpoint.

## Acceptance criteria

- [ ] With the engine binary and the 64×64 fixture landscape, `POST /v1/runs` ends in `succeeded`, and the output file route serves a valid `burn_probability.tif`.
- [ ] Engine exit codes map as follows: 0 to `succeeded`; 2, 3 and 5 to `failed` with `engine_error` (the API must have validated the request, so exit 2 means a bug and is logged); 4 to `failed` with `limit_exceeded`. Each mapping has a test using a stub executable.
- [ ] A run that exceeds `WILDFIRE_ENGINE_TIMEOUT_S` (default 120) is killed, and ends `failed` with `engine_error`. Test with a stub that sleeps.
- [ ] The arguments passed to the engine are built from run ids and configured directories only. A test asserts no user-supplied string reaches a command line or a file path.
- [ ] Ignition lat/lon is converted using the landscape manifest. Out-of-grid points return `ignition_outside_landscape`; non-burnable cells return `ignition_not_burnable` (read from `fuel.tif`, or from the manifest if it carries a flag, whichever the engine contract defines).
- [ ] An integration test marked `engine` runs the real binary and is skipped when `WILDFIRE_ENGINE_BIN` is unset. It is not required in CI yet.
- [ ] `ruff check` and `pytest -q` pass. CI `api` job is green.

## How to test

```
cd api
pytest -q                                   # unit tests, no engine needed
WILDFIRE_ENGINE_BIN=../sim/build/wildfire-sim \
WILDFIRE_LANDSCAPES_DIR=../sim/tests/fixtures \
pytest -q -m engine                         # real engine
```

## Notes for the agent

- The engine is a black box with a CLI. Never import or link engine code.
- Run the subprocess with a list of arguments (no shell), a fixed working directory, and a
  scrubbed environment.
- Write each run into its own empty directory under `WILDFIRE_RUNS_DIR/<run id>/`.
- Capture the engine's stderr into the run's log file. Do not return it to clients.
