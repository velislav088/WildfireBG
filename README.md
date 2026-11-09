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

Quick-start instructions are written as each module lands. Until then, see
`sim/README.md`, `api/README.md` and `web/README.md`.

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
