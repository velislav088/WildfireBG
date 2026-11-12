# WildfireBG

A browser tool for exploring where a wildfire is likely to spread in Bulgaria.
Click a point on a map, set the wind, and see a burn-probability map computed by
thousands of randomized spread simulations, run in parallel on a GPU.

> **Status:** Working educational prototype with CPU/CUDA simulation, API and a
> bilingual map interface. Tournament polish is in progress. See
> [`docs/plan.md`](docs/plan.md) for scope and schedule.

## What it is, and what it is not

- **Is:** an educational decision-support prototype with a transparent, documented
  spread model and an engine you can inspect.
- **Is not:** an operational wildfire forecast. Outputs are not validated for
  operational use. No language model runs inside the simulation.

## Repository layout

| Path | Purpose |
|------|---------|
| `sim/` | Simulation engine (C++17; CPU reference first, CUDA second) |
| `api/` | Job API (Python, FastAPI) and job worker |
| `web/` | Frontend (React, Vite, TypeScript, Leaflet, react-i18next) |
| `config/` | Model parameters (`spread_model.yaml`) |
| `docs/` | Plan, architecture, ADRs, contracts, data sources, report material |
| `agents/` | Context and task briefs for AI coding agents |
| `checkpoints/` | Session-end progress log, the handoff medium |
| `scripts/` | Repeatable helper scripts (data preparation, repository checks) |

The modules talk through documented contracts only:
[`docs/engine-interface.md`](docs/engine-interface.md) (api to engine) and
[`docs/api.md`](docs/api.md) (web to api). See [ADR-0004](docs/decisions/ADR-0004-modular-services-and-contracts.md).

## Quick start

With Docker Engine/Desktop and Compose v2.24+ installed, from a fresh clone:

```sh
docker compose -f deploy/docker-compose.yml up -d --build
```

Open <http://127.0.0.1:8180>. The stack includes PostgreSQL, migrations, the real CPU engine,
the API, a worker, a verified synthetic landscape and the web app. It needs no domain or
tunnel token. The first build downloads dependencies. Stop it with
`docker compose -f deploy/docker-compose.yml down` (data is retained).
For tailnet/public hosting, configuration and backups, see [`deploy/README.md`](deploy/README.md).

### Native development

One command starts the whole project on your machine: PostgreSQL, the API, a worker and the
web app.

```powershell
./scripts/dev/demo.ps1 start      # Linux and macOS: bash scripts/dev/demo.sh start
```

Open the address it prints (by default <http://127.0.0.1:5173>), choose a point on the map,
set the wind and run. `status` shows what is running, `stop` stops it, and `reset` also deletes
the local database.

**Set up once per checkout** (about ten minutes). You need Git, Python 3.12 or later, Node 20 or
later, a C++17 compiler and the PostgreSQL 16 programs (`pg_ctl`, `initdb`, `postgres`). No
database service and no Docker are needed. On Windows, in Developer PowerShell, from the
repository root:

```powershell
python -m venv api/.venv
api/.venv/Scripts/python.exe -m pip install -e "api[dev]" cmake
Push-Location web; npm ci; Pop-Location
api/.venv/Scripts/cmake.exe -S sim -B sim/build -A x64 -DWILDFIRE_ENABLE_CUDA=OFF -DWILDFIRE_BUILD_TESTS=OFF '-DCMAKE_POLICY_VERSION_MINIMUM=3.5'
api/.venv/Scripts/cmake.exe --build sim/build --config Release --parallel
```

Then create a file named `.env` in the repository root with one line that says where the
PostgreSQL programs are, for example `PG_BIN=C:/tools/pgsql/bin`.

The Linux commands, the other `.env` settings (ports, the GPU, the real Kresna Gorge tile) and
what to do when a step fails are in [`docs/runbook.md`](docs/runbook.md#run-the-demo-locally).
The demo scenarios are in [`docs/demo.md`](docs/demo.md). Each module also runs on its own: see
`sim/README.md`, `api/README.md` and `web/README.md`.

The native launcher remains useful for CUDA development and the offline presentation fallback.

## Language

The repository, code, comments, commits, documentation and decisions are in English.
User-facing interface text is in English and Bulgarian, routed through the i18n layer
([ADR-0005](docs/decisions/ADR-0005-english-repository-and-i18n-ui.md)).

## Data and attribution

Input data comes from Copernicus (DEM, land cover) and Open-Meteo (weather).
See [`docs/data/ATTRIBUTION.md`](docs/data/ATTRIBUTION.md).

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). Security reports go through
[`SECURITY.md`](SECURITY.md).

## License

GNU General Public License v3.0 or later. See [`LICENSE`](LICENSE).
Each source file carries an SPDX header:
`SPDX-License-Identifier: GPL-3.0-or-later`.
