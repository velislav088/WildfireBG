# WildfireBG

WildfireBG is a browser tool for exploring how wind and terrain shape wildfire spread
in Bulgaria. Choose an ignition point and set the wind. The CPU or CUDA engine runs an
ensemble of simulations and the map shows how often each cell burned. The results
are unvalidated educational estimates.

![Burn-probability map from a completed simulation in Kresna Gorge](docs/report/figures/figure-2-overlay.png)

**Try it: <https://homelab.tail2580a5.ts.net>** (home page `/`, map `/map`, live cluster `/cluster`).
It runs on the author's home server behind a Tailscale Funnel, with no custom domain. Three workers
share one queue: a CPU worker and a GTX 1660 GPU worker on the server, and an RTX 5050 GPU worker on a
laptop over the Tailscale network. If the laptop is off, the others serve the queue.

[English report](docs/report/report.md) · [Bulgarian report](docs/report/bg/report.md)

## What it is, and what it is not

- **Is:** an educational decision-support prototype with a transparent, documented spread
  model and an engine you can inspect.
- **Is not:** an operational wildfire forecast. Outputs are not validated for operational
  use. No language model runs inside the simulation.

## Repository layout

| Path | Purpose |
|------|---------|
| `sim/` | Simulation engine (C++17; CPU reference and CUDA) |
| `api/` | Job API (Python, FastAPI) and job worker |
| `web/` | Frontend (React, Vite, TypeScript, Leaflet, react-i18next) |
| `config/` | Model parameters (`spread_model.yaml`) |
| `deploy/` | Docker Compose stack, Caddy, worker installers, backups |
| `docs/` | Plan, architecture, decisions (ADRs), contracts, data sources, report material |
| `scripts/` | Repeatable helper scripts (data preparation, local stack, repository checks) |

The modules talk through documented contracts only:
[`docs/engine-interface.md`](docs/engine-interface.md) (API to engine) and
[`docs/api.md`](docs/api.md) (web to API). The repository, code and documentation are in
English; the interface is in English and Bulgarian.

## Quick start

With Docker Engine or Docker Desktop and Compose v2.24+, run this from the repository root:

```sh
docker compose -f deploy/docker-compose.yml up -d --build
```

Open <http://127.0.0.1:8180>, choose **Open the map** and run a simulation on
**Synthetic hills**. The stack starts PostgreSQL, applies migrations, generates the
synthetic landscape and runs the API, CPU worker and web app. The first build downloads
dependencies. To stop, run `docker compose -f deploy/docker-compose.yml down`.
Named volumes retain the data.

For native development or an offline demo, follow the
[native setup](docs/runbook.md#run-the-demo-locally), then run
`./scripts/dev/demo.ps1 start` on Windows or `bash scripts/dev/demo.sh start` on Linux.
The launcher prints the home page and health URLs. Add the
[Kresna Gorge landscape](docs/runbook.md#add-the-kresna-tile-optional) if you want to run on
real terrain. OpenStreetMap base tiles need internet access. Simulations and overlays
work offline once the native stack and landscape data are ready.

See the [deployment guide](deploy/README.md) for hosting and backups and the
[demo scenarios](docs/demo.md) for example runs.

## Development

- [Simulation engine](sim/README.md) and [engine interface](docs/engine-interface.md)
- [API and worker](api/README.md) and [HTTP API](docs/api.md)
- [English and Bulgarian web app](web/README.md)
- [Testing evidence](docs/testing.md)
- [Project plan](docs/plan.md), [contributing](CONTRIBUTING.md) and
  [security reports](SECURITY.md)

## Smoke check

For an end-to-end health check, run `python scripts/smoke.py <base-url>`; the native stack
also needs `--web-url` for its separate web port. The script and the temporary public uptime
watch (every 30 minutes) are described in the [runbook](docs/runbook.md#smoke-script-and-uptime-history-t-023).
The watch skips itself until the repository variable `PUBLIC_BASE_URL` is set to the public address.

## Licence and data

The code is licensed under the [GNU General Public License v3.0 or later](LICENSE).

- Elevation produced using Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and
  © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the
  European Union and ESA. All rights reserved.
- Land cover from Copernicus Global Land Service, Land Cover 100 m, collection 3,
  epoch 2019, Buchhorn et al., CC BY 4.0.
- Weather context from Open-Meteo, CC BY 4.0: the map can fill the wind fields once with the current
  wind at the ignition point. Simulations use the wind in the fields, which the user can change.
- Map tiles © OpenStreetMap contributors.
- The historical Kresna fire perimeter contains modified Copernicus Sentinel data 2017.

See the [data attributions](docs/data/ATTRIBUTION.md) and [data sources](docs/data/sources.md).
