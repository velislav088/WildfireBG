# WildfireBG: project report

> **Model.** The model, parameters and results here are those of model 0.3-provisional, now kept in
> [`config/spread_model-0.3.yaml`](../../config/spread_model-0.3.yaml). The comparison of the two
> engines (speed and equality), the web app timings and the eleven planned Kresna runs were measured on
> 0.2-provisional, which gives the same results ([parameter
> history](../model/spread-model.md#parameter-history)). Since 24 December 2026 the live model is
> 0.4-calibrated ([`calibration.md`](../model/calibration.md)); this text is not yet updated.
>
> **Status, 2 December 2026.** This is the English source of the Bulgarian documentation
> ([`bg/report.md`](bg/report.md), Appendix 1 of the regulations); extended explanations and evidence are
> in the [appendix](appendix.md). A fact changes here first, then in the Bulgarian texts (ADR-0020).
>
> **Rule:** every number is copied from a file in the repository and links to it. Computed values
> say so where they appear.

## 1. Problem and users

Wildfires in Bulgaria spread through steep terrain and mixed forest, shrub and grassland, and wind
can change their direction within hours. People learning how fires behave rarely have a tool that
shows *where* a fire is likely to go and *why*.

WildfireBG is a browser tool for that question. A user clicks an ignition point on a map, sets the
wind, and receives a **burn-probability map**: for each cell, the fraction of many randomized spread
simulations in which that cell burned ([glossary](../../agents/shared/glossary.md)).

Users ([project context](../../agents/shared/project-context.md)): fire planners and trainees, as an
educational decision-support aid; the public, to show how wind and terrain shape spread; and the
tournament jury.

**Existing tools.** Professional fire-behaviour simulators, such as FARSITE and FlamMap of the US Forest
Service, model a fire physically. They are desktop programs that need fuel-model maps and trained users,
and they are not made for a classroom or a public audience. WildfireBG does not compete with them: it is
an educational browser tool that shows the uncertainty of spread as a probability map, and it runs its
ensembles on a GPU.

What it is **not**: an operational forecast. Every output is an unvalidated educational estimate
(section 6). It has no user accounts, and no language model runs inside the simulation.

**Where to try it.** The public site is <https://homelab.tail2580a5.ts.net> (the home page `/`, the map
`/map` and the cluster page `/cluster`). It is served from the author's home server through a Tailscale
Funnel, with no custom domain ([ADR-0022](../decisions/ADR-0022-homelab-host-and-tunnel.md), section 3).
The project is called WildfireBG.

## 2. The model and its limits

The model is a stochastic cellular automaton on a regular raster: an educational approximation of
surface fire spread, **not** Rothermel's model, not FARSITE and not an operational forecast
([model specification](../model/spread-model.md)).

**Cells and steps.** The landscape is a grid of square cells (30 m on the real tile). Each cell is
unburned, burning (with a countdown) or burned. In each step, every burning cell first counts down;
then every cell still burning tries to ignite each unburned neighbour among its 8 neighbours, and each
try succeeds at random with probability *p*. New ignitions take effect at the end of the step
([step rule](../model/spread-model.md#step-rule); consequences in [appendix A](appendix.md#a-the-model-in-detail)).

```
p_ij = clamp( base[fuel(j)] × f_moisture × W(θ_ij) × S(s_ij), 0, max_ignition_probability )
W(θ) = exp( wind_coefficient × V × cos θ )      wind toward the neighbour raises p
S(s) = exp( slope_coefficient × tan s )         uphill raises p, downhill lowers it
```

**Parameters** come from one file, [`config/spread_model.yaml`](../../config/spread_model.yaml),
model version `0.3-provisional`: `wind_coefficient` 0.07 per m/s, `slope_coefficient` 1.5,
`max_ignition_probability` 0.95, `fuel_moisture_fraction` 0.30 (a multiplier, not a moisture content;
see the [parameter history](../model/spread-model.md#parameter-history)), and five fuel classes
(non-burnable, grass, shrub, forest, low cropland), each with a base ignition probability and a burn
duration in steps. The fuel table and a worked example are in [appendix A](appendix.md#a-the-model-in-detail):
for instance, grass on flat ground in calm air has p = 0.135 per step, and about 0.21 with a 6 m/s
wind blowing straight toward it (computed from the config).

**One simulation and an ensemble.** One simulation, an ensemble *member*, plays out one possible fire.
With other random numbers the fire takes another shape, so one member says little on its own. A run
simulates many independent members from the same ignition and wind (500 in the web app,
[demo evidence](../demo/README.md)) and counts, per cell, in how many it burned
([output definition](../model/spread-model.md#output)):

```
burn_probability(cell) = (number of members in which the cell burned) / (number of members)
```

A cell that burned in 350 of 500 members has probability 0.70. This is a frequency over model runs: how
likely a cell is to burn **under this model and these assumptions**, not in reality.

**Repeatable random draws.** Each random number is computed from the seed, the member, the step, the
burning cell and the neighbour, and nothing else ([ADR-0013](../decisions/ADR-0013-counter-based-rng.md)).
So a run can be repeated exactly from its recorded seed (the CPU result is byte-identical on the same
compiler and platform, a tested property, [engine contract](../engine-interface.md#determinism-guarantee)),
and the GPU can draw exactly the numbers the CPU draws, in any order (section 4).

**Limits, stated plainly** ([model specification](../model/spread-model.md#known-limitations)):

- **Parameters are provisional and uncalibrated**, chosen for a readable demonstration, not fitted to
  observed fires.
- **Not validated** against any fire yet (section 6).
- **No weather over time.** One constant wind per run, set by the user. A button, "Use the current wind
  here", fills the two wind fields once from the Open-Meteo forecast API (CC BY 4.0) for the ignition
  point; the model then uses the number in the field, as it would a typed one. No wind over terrain, no
  weather time series, no fuel moisture per cell.
- **A step is not a calibrated unit of time.** The app shows an approximate time next to the step
  (12 s per step, "≈ 80 min" for 400 steps). "The time scale is a rough estimate from one grass-fire model at wind of 3 to 12 m/s, good to about a factor of two. Forest has not been checked; for Kresna Gorge it is far too short, because the real fire lasted days."
  ([appendix A](appendix.md#a-the-model-in-detail)).
- No spotting (embers jumping ahead) and no crown fire. The fuel classes come from an assumed
  land-cover table (section 5).
- The model has a sharp threshold: small parameter changes can switch a fire from dying out to filling
  the map. Results are scenarios, not forecasts.

## 3. Architecture (engine, API, web)

Three modules talk only through documented contracts
([architecture](../architecture.md), [ADR-0004](../decisions/ADR-0004-modular-services-and-contracts.md)).

![Figure 1: WildfireBG architecture](figures/architecture.svg)

*Figure 1. Components and contracts. The web app calls the API server over HTTP. The API server and
the worker processes share PostgreSQL; there can be several workers, on one or several machines. A worker
runs the `wildfire-sim` engine as a subprocess, which reads the model parameters and the landscape
and writes the run output that the API server serves. The worker passes `--device cpu` or
`--device cuda` according to the operator's device policy. A text version is in
[appendix B](appendix.md#b-architecture-in-detail).*

- **Engine (`sim/`, C++17).** The command-line program `wildfire-sim run` reads a request, the model
  parameters and a landscape, and writes `burn_probability.tif` and a `run_manifest.json` that records
  everything needed to reproduce the run ([engine contract](../engine-interface.md)).
- **API (`api/`, Python and FastAPI).** Validates requests, converts the clicked point to a grid cell,
  chooses the seed and queues the run in PostgreSQL. A separate worker claims the run, starts the engine
  and records the result ([API contract](../api.md), [API README](../../api/README.md)).
- **Web (`web/`, React, Vite, Leaflet).** Three pages: the home page `/`, the map `/map` and the
  cluster page `/cluster`. The map has the wind controls (a compass with presets and the "use the
  current wind here" button), polling and the probability overlay; after a run, a result line says when,
  on which worker and device and in how long it was computed, a list keeps the last five runs of the
  session, and a time slider plays the fire's growth with the expected burned area so far. The cluster
  page shows the live workers and totals (below). All interface text goes through translation keys
  ([web README](../../web/README.md), [ADR-0005](../decisions/ADR-0005-english-repository-and-i18n-ui.md)).
- **Workers on three machines.** The public site is served by three real workers that share one
  PostgreSQL queue: a CPU worker in a container on the home server ("Homelab CPU"); a GPU worker on the
  same server, a GTX 1660, run as a systemd user service ("Homelab GTX 1660"); and a GPU worker on the
  author's laptop, an RTX 5050, which reaches the database over the Tailscale network ("Laptop RTX
  5050"). The public names come from `WILDFIRE_WORKER_PUBLIC_NAME`
  ([ADR-0025](../decisions/ADR-0025-public-cluster-telemetry.md)); `GET /v1/workers` lists them with their
  state and `GET /v1/stats` gives the totals ([API contract](../api.md#get-v1workers)). All three
  answered on 2 December 2026. A machine that is switched off shows as offline and the queue is
  served by the others.
- **Device.** The operator, not the web user, chooses `cpu` (default), `cuda` or `auto` (GPU, with a
  logged fallback to the CPU when CUDA is unavailable). Each run reports the device it used
  ([ADR-0015](../decisions/ADR-0015-api-engine-device.md), [appendix B](appendix.md#b-architecture-in-detail)).

![Figure 2: burn-probability overlay on the Kresna tile](figures/figure-2-overlay.png)

*Figure 2. Burn probability on the Kresna Gorge tile in the web app: 500 members, CPU engine, wind
6 m/s toward 225° (south-west), ignition in forest near the tile centre (white ring). Yellow is
near 100 %, purple near 0 %, and cells that never burned are transparent. Run
`run_735b542547d9461e977e184c955af621`, 6.9 s in the engine, recorded on 9 November 2026
([demo evidence](../demo/README.md)). Placement can be off by up to a few hundred metres at the far
edges ([appendix B](appendix.md#b-architecture-in-detail)). Map tiles © OpenStreetMap contributors.*

## 4. CPU and GPU: design and equivalence

**Why a CPU reference first.** A parallel, random GPU kernel is hard to debug without a known-correct
answer. The CPU engine was built first as the ground truth, and the CUDA engine is judged against
it ([ADR-0008](../decisions/ADR-0008-cpu-reference-before-cuda.md)).

**Why the GPU is faster.** The work is many small, independent, identical tasks: the members never
interact, and in each step every burning cell does the same short calculation for its 8 neighbours. A
CPU core does these one after another; a GPU runs thousands of threads at once, one per burning cell
per member. Both engines compile the same model header and draw identical random numbers
([appendix C](appendix.md#c-cpu-and-gpu-in-detail)).

**Equivalence result.** Required tolerance: `|p_cpu − p_gpu| ≤ 0.01` in every cell
([model specification](../model/spread-model.md#equivalence-tolerance-cpu-versus-cuda)). Five scenarios,
each with seeds 11, 22 and 33 and 500 members (table copied unchanged from
[`docs/model/benchmarks.md`](../model/benchmarks.md#equivalence-cpu-versus-cuda)):

| Scenario | What it stresses | Grid | Max \|p_cpu − p_gpu\| | Cells differing (worst seed) | Burned cells (largest) |
|----------|------------------|------|-----------------------|------------------------------|------------------------|
| flat | Fuel and draws only: uniform grass, flat, calm | 256 × 256 | **0** | 0 | 65,503 |
| wind | Wind factor: uniform grass, flat, 12 m/s toward east | 256 × 256 | **0** | 0 | 48,770 |
| slope | Slope factor up and down: grass on a north–south ridge (0.5 m/m flanks), calm | 256 × 256 | **0** | 0 | 14,752 |
| mixed fuel | All five fuel classes, flat, 6 m/s toward north-east | 256 × 256 | **0** | 0 | 48,221 |
| kresna tile | Real DEM and land cover (T-008), 6 m/s toward north-east | 512 × 512 | **0** | 0 | 59,165 |

All 15 runs gave identical maps on the RTX 5050 Laptop GPU. They were repeated on 12 November 2026
on a second, older GPU, a GTX 1660 under Linux, with the same result: maximum difference 0 and the
same burned-cell counts ([benchmarks](../model/benchmarks.md#second-gpu-gtx-1660-sm_75)). The test can fail: a deliberate 5 %
change to the GPU wind factor gave differences of 0.16 to 0.23
([benchmarks](../model/benchmarks.md#equivalence-cpu-versus-cuda)). Scope and caveats are in
[appendix C](appendix.md#c-cpu-and-gpu-in-detail).

**Equivalence is not accuracy.** It shows that the fast GPU engine computes *the same model* as the
simple CPU engine. It says nothing about whether the model matches real fires: two engines that agree
perfectly can both be wrong. That is validation's question (section 6).

**Speed** (engine benchmark, table copied unchanged from
[`docs/model/benchmarks.md`](../model/benchmarks.md#speed-cpu-versus-cuda)). 512 × 512 cells of 30 m,
500 members, 400 steps, median of 5 runs of the full command-line pipeline. NVIDIA GeForce RTX 5050
Laptop GPU, driver 621.14, CUDA 13.5, against **one** thread of an AMD Ryzen 7 260
([environment](../model/benchmarks.md#environment)):

| Landscape | Wind | CPU, one thread | CUDA (RTX 5050) | Speed-up |
|-----------|------|-----------------|-----------------|----------|
| generated (sum of sines, `wildfire-bench` default) | 6 m/s | 4.61 s | 0.347 s | **13.3×** |
| generated (sum of sines) | 0 m/s | 3.30 s | 0.276 s | **11.9×** |
| `synthetic-01` (T-004, seed 7) | 6 m/s | 5.15 s | 0.383 s | **13.4×** |
| `synthetic-01` (T-004, seed 7) | 0 m/s | 2.01 s | 0.205 s | **9.8×** |

The target was 5× or more. A multi-threaded CPU engine would narrow the gap; it was not built or
measured. In the web app the speed-up a user sees is smaller: on the Kresna tile the engine took 1.26 s
on the GPU against 6.95 s on the CPU, and the browser waited 4.4 s against 8.5 s
([device-selection record](../demo/README.md#device-selection-wil-29)). Benchmark time, engine time and
browser time measure different spans and are not comparable
([appendix C](appendix.md#c-cpu-and-gpu-in-detail)).

## 5. Data and licences

Every dataset is listed with its licence and status in [`docs/data/sources.md`](../data/sources.md).

| ID | Dataset | Use | Licence |
|----|---------|-----|---------|
| S0 | Synthetic landscape (generated by the project) | Tests and first demo | GPL-3.0-or-later |
| D1 | Copernicus DEM GLO-30, public instance | Elevation and slope | Copernicus WorldDEM-30 "Full, Free & Open" licence |
| D2 | Copernicus Global Land Service Land Cover 100 m, collection 3, epoch 2019 (v3.0.1) | Fuel classes | **CC BY 4.0** |
| D5 | Kresna 2017 burned area, rebuilt from Copernicus Sentinel-2 L2A (22 Aug and 1 Sep 2017) | Validation target | Copernicus Sentinel data, free and open ("Contains modified Copernicus Sentinel data 2017") |

**The real landscape: Kresna Gorge.** One real tile is built from D1 and D2 by a reproducible script,
centred at 41.8 N, 23.15 E, in UTM zone 34N (EPSG:32634), 512 × 512 cells of 30 m
([tile manifest](../../data/landscapes/kresna/manifest.json)). Elevation is resampled bilinearly. Land
cover is resampled by nearest neighbour, so the fuel map has an effective resolution of about 100 m, not
30 m ([sources](../data/sources.md#resampling-real-landscapes)).

**Observed versus assumed.** Elevation and land cover are observed data products. The fuel class of
each cell comes from a land-cover to fuel table that is an **assumption**: no verified fuel map for
Bulgaria is available ([sources](../data/sources.md#land-cover-to-fuel-classes-assumption)). The
parameters, the wind and the fuel moisture are assumptions or user scenarios as well. Real terrain makes
the map geographically meaningful (slope from real elevation, fire stopped by mapped water, bare ground
and settlements) but not validated ([appendix D](appendix.md#d-data-in-detail)).

**Required attribution**, quoted exactly from
[`docs/data/ATTRIBUTION.md`](../data/ATTRIBUTION.md#text-for-the-app-footer). Open-Meteo (D4) is
credited there. The model does not read its data: the app only fills the wind field from it when the
user presses "Use the current wind here", and wind is otherwise set by the user.

> Elevation: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and
> Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.
> Land cover: Copernicus Global Land Service, Land Cover 100 m, collection 3, epoch 2019 (v3.0.1),
> Buchhorn et al., doi:10.5281/zenodo.3939050, CC BY 4.0.
> Weather data by Open-Meteo.com (CC BY 4.0), https://open-meteo.com

The full land-cover citation is in [appendix D](appendix.md#d-data-in-detail).

## 6. Validation status

**A first comparison has been run, and it overlaps poorly.** There is no accuracy figure to quote
as a success, and every output is still presented as an unvalidated educational estimate. The result
is below, as it came out.

**The observed fire is now prepared.** The validation case is the Kresna Gorge fire of 24–30 August
2017. Its burned area was rebuilt by the project from two Copernicus Sentinel-2 images, taken before
(22 August) and after (1 September) the fire, with the difference Normalized Burn Ratio (dNBR) and a
threshold of 0.1. The result is **2,175.6 ha** in two connected parts. On the Kresna grid it covers
24,164 cells (2,174.8 ha), all inside the tile ([sources, row D5](../data/sources.md)). The input
images are pinned by SHA-256, so the perimeter can be rebuilt exactly
([scripts README](../../scripts/data/README.md#observed-burned-area-perimeter-t-011a)).

**How far to trust it.** Gikov and Dimitrov (2019) mapped the same fire with the same index from a
different pair of images (23 July and 1 September). Their areas are close to ours at each threshold:

| dNBR threshold | This project | Gikov and Dimitrov (2019) |
|---|---|---|
| 0.10 | 2,175.6 ha | 2,111 ha |
| 0.15 | 1,955.9 ha | 1,947.9 ha |
| 0.20 | 1,779.3 ha | 1,795.4 ha |

The threshold is the main uncertainty: it moves the area by about 400 ha. The perimeter is a satellite
estimate at 20 m, not a field survey, and dNBR also picks up changes that are not fire
([sources, row D5](../data/sources.md)).

**The comparison.** The overlap (Jaccard index) between the area above a burn-probability threshold
and the observed burned area was computed for eleven runs whose settings were written down before
running them ([plan and results](../model/validation.md)). From the assumed ignition near the village of
Mechkul, with 6 m/s wind toward 225° and 400 steps, the Jaccard index is **0.00** at the 0.5 threshold.
The best of the eleven runs reaches **0.11** (wind toward 90°). The predicted area is of the right
order (about 2,700 to 3,200 ha against 2,175 ha observed) but lies in the wrong place: the assumed
ignition cell is about 1 km outside the real scar, which lies mostly east of it.

**A fitted reconstruction (not a validation).** In a second, separate experiment the ignition cell, the
wind direction, the wind speed and the number of steps were searched for after the burned area was
known (1,512 engine runs: 241 s of engine time on the GPU, 2,172 s on the CPU, with identical results). The best overlap is a Jaccard index of **0.23** at the
0.5 threshold, with a predicted area of about twice the observed one. This shows how well the model can
reproduce the scar when it is helped; it does not show that the model predicts a fire, and no
parameter of the model was changed ([Part 3](../model/validation.md#part-3-fitted-reconstruction-17-november-2026)).

**What this means.** It shows that, with an assumed ignition point and an unknown wind, the model's
high-probability area can miss a real fire. This is a poor comparison, not a successful validation. The
unknown ignition and wind are a plausible reason, but the experiment cannot separate them from model
error, so it does not show that the spread model is wrong or right: one fire is one sample,
no wind record was available, and the observed area itself is uncertain by about 20 percent. No
parameter was changed to improve the score. A fair test needs a surveyed ignition point and a wind
record for 24 to 29 August 2017 ([validation.md](../model/validation.md), "Future work").

**A rough speed check.** A separate check of the simulated speed of spread against the published
Cheney et al. (1998) grassland model ([plausibility.md](../model/plausibility.md)) finds, for grass, a
plausible speed at moderate and strong wind if one step lasted about 12 s (the scale the model now uses;
the earlier 60 s was 4 to 6 times too slow), but fast spread in calm air and a weak growth with wind. Shrub and forest could not be
checked because no published rates could be verified. No parameter was changed.

What *has* been checked: the engine follows its rules (unit tests), runs repeat exactly, the GPU matches
the CPU, and wind and slope push the fire the expected way. The overlap with one real burned area was
checked and was poor. The parameters, the fuel table and the real duration of a step remain unvalidated
([appendix E](appendix.md#e-what-has-been-checked-and-what-has-not)).

This section quotes the Jaccard numbers of [validation.md](../model/validation.md) unchanged.

## 7. How to run it

The demo runs locally with one command ([runbook](../runbook.md#run-the-demo-locally)):

0. **With Docker only:** `docker compose -f deploy/docker-compose.yml up -d --build` starts PostgreSQL,
   the API, a CPU worker and the web app on the synthetic landscape; open <http://127.0.0.1:8180>
   ([deployment guide](../../deploy/README.md)). The steps below are the native route, which also gives
   the GPU engine and the Kresna tile.
1. **Prerequisites, once:** Python 3.12+, Node 20+, a C++ compiler, CMake and PostgreSQL 16. Install the
   API and web dependencies and build the engine
   ([runbook](../runbook.md#prerequisites-once-per-clean-checkout)). The CUDA engine is an optional build
   ([sim README](../../sim/README.md#cuda-build-optional)).
2. **Start:** `./scripts/dev/demo.ps1 start` on Windows, or `bash scripts/dev/demo.sh start` on Linux
   ([runbook](../runbook.md#linux-entry-point)). It starts a private PostgreSQL database, the API
   server, the worker and the web app.
3. **Kresna tile (optional):** build it once with `scripts/data/make_bulgaria_landscape.py`
   ([runbook](../runbook.md#add-the-kresna-tile-optional)).
4. **One engine run by hand:** `wildfire-sim run --config config/spread_model.yaml --request <request.json>
   --landscape <dir> --out <empty dir> [--device cpu|cuda]`
   ([engine contract](../engine-interface.md#invocation)).

**Maintaining it.** All model parameters are in one file (`config/spread_model.yaml`); a change is recorded
with its reason and a new model version ([parameter history](../model/spread-model.md#parameter-history)).
A new region is built with `scripts/data/make_bulgaria_landscape.py` and placed in the landscape directory,
from which the API lists every landscape that has a manifest
([`landscapes.py`](../../api/wildfirebg_api/landscapes.py)); no code changes. Dependencies are updated by
automated pull requests ([`.github/dependabot.yml`](../../.github/dependabot.yml)) that pass the same checks
as every other change. The operating steps are in the [runbook](../runbook.md).

**Public site.** <https://homelab.tail2580a5.ts.net> runs the same Compose stack on the home server,
published by Tailscale Funnel; the host and its risks are in
[ADR-0022](../decisions/ADR-0022-homelab-host-and-tunnel.md) and the
[operations guide](../deployment-operations.md). [`scripts/smoke.py`](../../scripts/smoke.py) checks health,
the landscapes, a small run and the web root ([runbook](../runbook.md#smoke-script-and-uptime-history-t-023)),
and a scheduled workflow ([`uptime.yml`](../../.github/workflows/uptime.yml)) runs it every 30 minutes once the
repository variable `PUBLIC_BASE_URL` is set. The code is public at github.com/velislav088/WildfireBG.
If the site or the network fails at the defence, the same demo runs locally with one command.

## 8. How it was built

**Decisions are written down.** Each lasting technical choice has a short decision record (ADR) with
its context, the options and the consequences: 25 so far, from the licence (GPL-3.0-or-later,
[ADR-0002](../decisions/ADR-0002-license-gpl-3.md)) to the CPU reference before CUDA
([ADR-0008](../decisions/ADR-0008-cpu-reference-before-cuda.md)) and the repeatable random draws
([ADR-0013](../decisions/ADR-0013-counter-based-rng.md)) ([`docs/decisions/`](../decisions/)).

**Contracts between the parts.** The engine's command line and files
([`docs/engine-interface.md`](../engine-interface.md)), the HTTP API ([`docs/api.md`](../api.md)) and
the schema of the parameter file ([`config/spread_model.yaml`](../../config/spread_model.yaml)) change
only through a decision record and the maintainer's approval
([ADR-0004](../decisions/ADR-0004-modular-services-and-contracts.md)). Each part can be rebuilt or
replaced on its own as long as it keeps its contract.

**Every change is tested before it is merged.** Each change goes through a pull request, and continuous
integration runs six jobs on it: repository checks (licence headers, commit messages and the freshness of the
testing page), the engine (C++, CMake, GoogleTest), the API (Python, pytest), the web app (TypeScript,
Vitest), the browser end-to-end tests (Playwright, with axe accessibility checks) and the deployment
(images built and a real CPU stack started) ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)).
A seventh job runs the GPU tests on a self-hosted runner with the maintainer's GPU after a merge to
`main` that changes an engine input, and is skipped when that machine is offline. The numbers below are
test **definitions** counted from the source by
[`scripts/docs/testing_evidence.py`](../../scripts/docs/testing_evidence.py) and checked for freshness in CI
([`docs/testing.md`](../testing.md)); parametrised tests run as more cases than definitions.

| Part | Framework | Test definitions |
|------|-----------|------------------|
| Engine (`sim/tests/`) | GoogleTest: 63 on the CPU, 13 on the GPU (7 of them compare CPU and GPU) | 76 |
| API (`api/tests/`) | pytest | 155 |
| Web app (`web/src/`) | Vitest | 152 |
| Browser flows (`web/e2e/`) | Playwright, 10 of them with axe | 58 |
| Deployment (`deploy/test_*.py`) | pytest | 27 |
| Launchers and scripts (`scripts/**/test_*.py`) | pytest | 131 |

**Work is tracked and handed over in writing.** Tasks, owners and due dates are tracked in Linear, and
the maintainer decides scope and approves contract changes. Each work session ends with a written
checkpoint in [`checkpoints/`](../../checkpoints/), so the next session starts from the repository
alone. Commits follow Conventional Commits
([ADR-0006](../decisions/ADR-0006-conventional-commits-and-release-notes.md)).

**Security against common attacks.** The API validates every request against a typed model and
rejects a body above a size limit, an ensemble or a grid above its cap, and more runs per client than
the hourly rate limit (`429` with `Retry-After`) ([`api/wildfirebg_api/limits.py`](../../api/wildfirebg_api/limits.py),
[`settings.py`](../../api/wildfirebg_api/settings.py)). Behind a proxy, the client address is taken
only from trusted hops of `X-Forwarded-For`, never from the caller's own claim. Output files are looked
up by run id and a fixed file name, never by a path from user input ([API contract](../api.md)). Database
queries are parameterised, and the engine runs as a separate process with a time limit
([`engine.py`](../../api/wildfirebg_api/engine.py)).

**Standards and interoperability.** The API is a REST API over HTTP with JSON, and FastAPI publishes its
OpenAPI description at `/openapi.json`, which the API tests read
([`api/tests/test_contract.py`](../../api/tests/test_contract.py)). The rasters are GeoTIFF files, so any
GIS program can open them.

**Stages.** From the commit history of `main` and the session notes in [`checkpoints/`](../../checkpoints/):

| Dates (2026) | Stage |
|--------------|-------|
| 8 November | Licence, decision records and contracts; the CPU reference engine and its command line; the API skeleton; the synthetic landscape; the first map |
| 9 November | Repeatable counter-based random draws; the CUDA engine, equal to the CPU reference; the Kresna landscape from Copernicus data; the real engine in the API; the Bulgarian interface; keyboard and phone access; public service limits |
| 9 to 10 November | The observed 2017 Kresna burned area from Sentinel-2, the comparison and a sensitivity sweep; the redesigned map app; the arrival-time raster; the Bulgarian report |
| 12 to 17 November | The check on a second GPU (GTX 1660); run outputs in PostgreSQL; queue rules for workers on several machines; the arrival-time route; the approximate time scale |
| 29 November | A check of the whole history before the repository was made public; the builder of the Bulgarian slide deck; the time slider, which plays the fire's growth over the run |
| 30 November to 2 December | The Docker and Tailscale Funnel deployment on the home server; the laptop and the GTX 1660 as workers of the same queue; the cluster API and the `/cluster` page; the home page; the wind compass and the current wind; the result line and the session history; the smoke script and the uptime workflow |

**Roles.** The author chose the problem and the scope, decides every technical choice and contract change,
directs and reviews the work, and tests the application. Much of the code and the text was written by two
AI coding agents, Claude Code and OpenAI Codex, under the author's direction: each change is a pull
request that passes the automated checks and a review before it is merged.

## 9. Future work

- **A fair validation:** the comparison with the Kresna 2017 fire is done and poor (section 6); a fair
  test needs a surveyed ignition point and a wind record, and calibration only if it shows a clear bias.
- **Weather:** wind that varies over time from historical or forecast data (today the app only fills one constant wind from the current forecast), and fuel moisture per cell.
- **Physics:** spotting, crown fire, and wind adjusted to terrain.
- **Fuel map:** a verified Bulgarian fuel-model map instead of the land-cover table.
- **Coverage and placement:** more Bulgarian tiles, and an overlay drawn from exact projected bounds.

## Sources for this report

Model: [`docs/model/spread-model.md`](../model/spread-model.md),
[`config/spread_model.yaml`](../../config/spread_model.yaml). Measurements:
[`docs/model/benchmarks.md`](../model/benchmarks.md), [`docs/demo/README.md`](../demo/README.md). Data:
[`docs/data/sources.md`](../data/sources.md), [`docs/data/ATTRIBUTION.md`](../data/ATTRIBUTION.md).
Decisions: [`docs/decisions/`](../decisions/). Contracts: [`docs/engine-interface.md`](../engine-interface.md),
[`docs/api.md`](../api.md). Extended material: [appendix](appendix.md). Literature: Gikov and Dimitrov
(2019), doi:10.3897/jbgs.2019.40.2 (CC BY 4.0), as listed in [`ATTRIBUTION.md`](../data/ATTRIBUTION.md#literature-cited).
