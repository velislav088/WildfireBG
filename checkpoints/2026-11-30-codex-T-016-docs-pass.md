# Checkpoint: 2026-11-30, Codex, T-016 final documentation pass

- **Agent:** Codex, API lane
- **Branch:** `docs/T-016-final-docs`
- **Issue:** WIL-51
- **Base:** `975090f5`, also the local `origin/main` ref at the start and end of the pass

## Checked and changed

| File | Checked against | Changes |
| --- | --- | --- |
| `README.md` | Base Compose services and ports, native launchers, report figures and data attribution files | Shortened the introduction and quick start. Added the existing Kresna result screenshot, links to both reports and the public address note. Listed map and terrain data credits and linked the licence and module guides. |
| `api/README.md` | `pyproject.toml`, API settings and environment templates, migrations, app and service, queue, engine adapter, worker and test fixtures | Clarified standalone setup, CORS, device policy, landscape origin and bounds, leases and retention. Documented the required and optional outputs, their missing-file responses and how to run the OpenAPI test. |
| `web/README.md` | Vite and Playwright configuration, package scripts, router, API adapters, locales, map code, raster fixtures and browser tests | Corrected the home and map routes, adapter selection and same-origin Docker build. Described the landscape frame and arrival-time control, updated the checks and manual smoke steps, and noted the pending cluster and guide pages. |
| `docs/runbook.md` | Root and deployment environment templates, Compose files and wrapper, Caddy, worker installers, demo launchers, data scripts and the GPU CI workflow | Documented homelab and Funnel settings and links, Windows and Linux setup and data retention, and private worker configuration. Replaced the old demo evidence procedure with the current canvas smoke test. |
| `docs/api.md` | FastAPI route declarations, generated OpenAPI, Pydantic models, service and queue, landscape and worker code, and the accepted ADRs | Corrected the schema URL, example IDs and ignition, parameter ranges, status and download descriptions, and device and arrival-time fields. All eight operations are documented. There is no workers or stats route in this checkout. |

## Decisions and contracts

- The README uses `docs/report/figures/figure-2-overlay.png`, an existing screenshot
  of a succeeded Kresna simulation. It uses the native setup steps in the runbook.
- `docs/api.md` describes the existing HTTP contract. Routes, payloads and stable
  error codes were preserved. There was no new ADR or change to the engine or
  spread-model contracts.

## Tests and checks

| Command or check | Result |
| --- | --- |
| `docker compose -f deploy/docker-compose.yml config --quiet` | Exited 0. Docker warned that the client configuration file could not be read. |
| `docker compose -p wildfirebg-t016-docs -f deploy/docker-compose.yml up -d --build` | Exited 1 before getting the PostgreSQL image. The Docker daemon's named pipe was unavailable. Image builds, service startup, migration, health, browser run and shutdown were unverified. |
| `py -3.12 -m venv api/.venv` and `api/.venv/Scripts/python.exe -m pip install -e 'api[dev]' cmake` | The venv was created. Pip could not download the build dependency `setuptools>=75` because the sandbox denied the network connection. The temporary venv was moved out of the checkout. |
| `./scripts/dev/demo.ps1 status` and `start` | The default PowerShell policy blocked script execution. The documented `RemoteSigned` invocation reached the checks for the venv and its dependencies. With the existing Python 3.14 dependencies, calling the checkout's `local_stack.py` reported the demo stopped and then stopped startup at the missing engine binary. |
| Windows CPU CMake configure | The Visual Studio generator did not identify a C++ compiler, including from Developer PowerShell with `cl.exe` on PATH. The Ninja retry could not execute Ninja under the sandbox. Build, native PostgreSQL initialization, migrations, API and worker startup, Vite startup and a browser run remain unverified. |
| `python -X utf8 -m pytest -q -p no:cacheprovider tests/test_contract.py` from `api/` | Used an existing Python 3.14 environment with this checkout on the import path. Pytest reported one setup error because PostgreSQL 16 tooling and a test database URL were absent. |
| Contract assertions with FastAPI `TestClient` | Called the existing test against this checkout's live in-process `/openapi.json` without the PostgreSQL fixture. The route, error code, status and bounds assertions passed. All five JSON examples also validated against their Pydantic models. |
| Synthetic landscape example | Generated seed 7 at 512 × 512 in temporary storage. Both raster checksums matched the committed manifest. The API returned the documented bounds when rounded and resolved the example ignition to burnable row 261, column 249. |
| `npm.cmd run check:locales` and `npm.cmd run check:tokens` from `web/` | Both passed. The locales matched on 145 keys. `node_modules` was absent. Skipped `npm ci`, lint, typecheck, Vitest, builds and Playwright. |
| Temporary recursive Markdown link check | Checked 232 relative links and images across 42 reachable Markdown pages, including heading fragments and tracked path case. Zero broken. The script is outside the checkout. |
| `git --no-optional-locks diff --check` and review of added lines | Passed. Local loopback examples remain for development. No deployment address or credentials were added. |

## Blockers and open questions

- Linear listed T-014 and T-024 as in progress. The requested checkout audit is complete.
  Hosted, GPU and post-reboot checks still need the deployed stack.
- The Windows execution restrictions, Docker daemon, PostgreSQL 16 and missing web
  dependencies limited local execution as recorded above. Linux native startup
  was checked against the shared launcher source.

## Next three actions

1. [maintainer] Run the Compose quick start through a completed map simulation on a machine with Docker running.
2. [maintainer] Run the normal PostgreSQL-backed contract test and the native quick start with dependencies installed.
3. [maintainer] Record the public address after deployment and run the hosted smoke checks.

## Notes for the next session

The five documentation edits and this checkpoint are local to the supplied checkout.
Git state and the Linear issue were left as supplied. The demo evidence helper
still assumes an image overlay. The runbook now points to manual smoke steps
for collecting current screenshots and run IDs.
