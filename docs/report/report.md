# WildfireBG: project report (draft)

> **Draft status (T-022, Linear WIL-40).** Structure and content are in place. The **length and
> format are not tuned yet**: they wait on the reglament decision M-08 (WIL-41). Until then the target
> stays "about 5 pages" from the issue, and no section has been cut or padded to fit a page count.
> Open items are marked **[TODO]**.
>
> **Rule for this document:** every number is copied from a file in the repository and links to it.
> No number is written from memory. When a source changes, update the number from the source.

## 1. Problem and users

Wildfires in Bulgaria spread through steep terrain and mixed forest, shrub and grassland, and wind
can change their direction within hours. People learning how fires behave rarely have a tool that
shows *where* a fire is likely to go and *why*.

WildfireBG is a browser tool for that question. A user clicks an ignition point on a map, sets the
wind, and receives a **burn-probability map**: for each cell, the fraction of many randomized spread
simulations in which that cell burned ([glossary](../../agents/shared/glossary.md)).

Users ([project context](../../agents/shared/project-context.md)):

- fire planners and trainees, as an educational decision-support aid;
- the public, to show how wind and terrain shape spread;
- the tournament jury, who assess the explanation, the technical depth and a working demo.

What it is **not**: an operational forecast. Every output is an unvalidated educational estimate
(section 6). It has no user accounts, and no language model runs inside the simulation.

## 2. The model and its limits

The model is a stochastic cellular automaton on a regular raster: an educational approximation of
surface fire spread, **not** Rothermel's model, not FARSITE and not an operational forecast
([model specification](../model/spread-model.md)).

**State and steps.** Each cell is unburned, burning (with a countdown) or burned. In each step,
every burning cell tries to ignite each unburned neighbour among its 8 neighbours. New ignitions take
effect at the end of the step, so fire cannot chain across several cells within one step.

**Ignition probability** from burning cell *i* to neighbour *j*
([model specification](../model/spread-model.md)):

```
p_ij = clamp( base[fuel(j)] × f_moisture × W(θ_ij) × S(s_ij), 0, max_ignition_probability )
W(θ) = exp( wind_coefficient × V × cos θ )      wind toward the neighbour raises p
S(s) = exp( slope_coefficient × tan s )         uphill raises p, downhill lowers it
```

**Parameters** come from one file, [`config/spread_model.yaml`](../../config/spread_model.yaml),
model version `0.2-provisional`: `wind_coefficient` 0.07 per m/s, `slope_coefficient` 1.5,
`max_ignition_probability` 0.95, `fuel_moisture_fraction` 0.30, and five fuel classes (non-burnable,
grass, shrub, forest, low cropland), each with a base ignition probability and a burn duration.
Why `fuel_moisture_fraction` is 0.30, and what changed from 0.10, is recorded in the
[parameter history](../model/spread-model.md#parameter-history).

**Ensemble.** One run simulates many independent members, each with its own random draws, and
counts in how many each cell burned. Draws are *counter-based* ([ADR-0013](../decisions/ADR-0013-counter-based-rng.md)):
the random number for one neighbour test depends only on the seed, the member, the step, the cell and
the neighbour. The same request and seed always give the same result, which is a tested property
([engine contract](../engine-interface.md#determinism-guarantee)).

**Limits, stated plainly** ([model specification](../model/spread-model.md#known-limitations)):

- **Parameters are provisional and uncalibrated.** They were chosen so the demonstration is readable,
  not fitted to observed fires. Changing them changes the results.
- **One fire for validation, and it is not done yet** (section 6).
- **No live weather.** Wind is one constant speed and direction set by the user. There is no wind
  over terrain, no weather time series and no fuel moisture per cell.
- No spotting (embers jumping ahead) and no crown fire.
- Land cover is mapped to fuel classes by a simple table, which is itself an assumption (section 5).
- The model has a sharp threshold. Small parameter changes can switch a fire from dying out to filling
  the map, so results are scenarios, not forecasts
  ([model specification](../model/spread-model.md#known-limitations)).

## 3. Architecture (engine, API, web)

Three modules talk only through documented contracts
([architecture](../architecture.md), [ADR-0004](../decisions/ADR-0004-modular-services-and-contracts.md)):

```
┌───────────────┐   HTTPS/JSON    ┌────────────────┐   CLI + files    ┌──────────────────┐
│  web (React)  │ ──────────────▶ │  api (FastAPI) │ ───────────────▶ │  sim (C++ engine)│
│  Leaflet map  │  docs/api.md    │  job routes    │  engine-interface│  CPU reference   │
│  i18n         │ ◀────────────── │  worker loop   │ ◀─────────────── │  CUDA            │
└───────────────┘                 └───────┬────────┘                  └────────▲─────────┘
                                          │ SQL                                 │ reads
                                  ┌───────▼────────┐              config/spread_model.yaml
                                  │ PostgreSQL 16  │
                                  │ runs + queue   │
                                  └────────────────┘
```

![Figure 1: WildfireBG architecture](figures/architecture.svg)

*Figure 1. Components and contracts. The web app calls the API server over HTTP. The API server and
a separate worker process share PostgreSQL. The worker runs the `wildfire-sim` engine as a
subprocess, which reads the model parameters and the landscape and writes the run output that the
API server serves. Text version above, from [`docs/architecture.md`](../architecture.md).*

- **Engine (`sim/`, C++17).** A command-line program, `wildfire-sim run`. It reads a request, the
  model parameters and a landscape, and writes `burn_probability.tif` and a `run_manifest.json`
  that records everything needed to reproduce the run. Its interface, inputs, outputs and exit codes
  are fixed in the [engine contract](../engine-interface.md).
- **API (`api/`, Python and FastAPI).** It validates requests, converts the clicked point to a grid
  cell, queues the run in PostgreSQL, and has a worker that runs the engine as a separate process and
  serves the result ([API contract](../api.md), [API README](../../api/README.md)).
- **Web (`web/`, React, Vite, Leaflet).** The map, the wind controls, polling, and the probability
  overlay. All interface text goes through translation keys, so a Bulgarian interface can be added
  ([web README](../../web/README.md), [ADR-0005](../decisions/ADR-0005-english-repository-and-i18n-ui.md)).

![Figure 2: burn-probability overlay on the Kresna tile](figures/figure-2-overlay.png)

*Figure 2. Burn probability on the Kresna Gorge tile in the web app: 500 members, CPU engine, wind
6 m/s toward 225° (south-west), ignition in forest near the tile centre (white ring). Yellow is
near 100 %, purple near 0 %, and cells that never burned are transparent. Run
`run_735b542547d9461e977e184c955af621`, 6.9 s in the engine, recorded on 9 November 2026
([demo evidence](../demo/README.md)). Map tiles © OpenStreetMap contributors.*

## 4. CPU and GPU: design and equivalence

**Why a CPU reference first.** A parallel, random GPU kernel is hard to debug without a known-correct
answer. The CPU engine was built first as the ground truth, and the CUDA engine is judged against
it ([ADR-0008](../decisions/ADR-0008-cpu-reference-before-cuda.md)).

**How the GPU version works.** One GPU thread handles one burning cell of one ensemble member, so all
members and all fire fronts advance in parallel. The model formulae live in one header that both
engines compile ([sim README](../../sim/README.md#cuda-engine)). Because the random draws are
counter-based (section 2), the GPU draws exactly the same numbers as the CPU, whatever order the
threads run in ([ADR-0013](../decisions/ADR-0013-counter-based-rng.md)). The GPU build turns off fused
multiply-add, so its arithmetic rounds like the CPU's ([benchmarks](../model/benchmarks.md#environment)).
The user picks the engine with `--device cpu|cuda`, and the CPU stays the default
([engine contract](../engine-interface.md#invocation)).

**Equivalence result.** The required tolerance is `|p_cpu − p_gpu| ≤ 0.01` in every cell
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

The two engines produce identical maps. The test can detect a difference: a deliberate 5 % change to
the GPU wind factor made it fail with differences of 0.16 to 0.23
([benchmarks](../model/benchmarks.md#equivalence-cpu-versus-cuda)).

**Speed** (table copied unchanged from [`docs/model/benchmarks.md`](../model/benchmarks.md#speed-cpu-versus-cuda)).
512 × 512 cells of 30 m, 500 members, 400 steps, median of 5 runs of the full command-line run.
NVIDIA GeForce RTX 5050 Laptop GPU, driver 621.14, CUDA 13.5, against one thread of an AMD Ryzen 7 260
([environment](../model/benchmarks.md#environment)):

| Landscape | Wind | CPU, one thread | CUDA (RTX 5050) | Speed-up |
|-----------|------|-----------------|-----------------|----------|
| generated (sum of sines, `wildfire-bench` default) | 6 m/s | 4.61 s | 0.347 s | **13.3×** |
| generated (sum of sines) | 0 m/s | 3.30 s | 0.276 s | **11.9×** |
| `synthetic-01` (T-004, seed 7) | 6 m/s | 5.15 s | 0.383 s | **13.4×** |
| `synthetic-01` (T-004, seed 7) | 0 m/s | 2.01 s | 0.205 s | **9.8×** |

The target was 5× or more ([benchmarks](../model/benchmarks.md#speed-cpu-versus-cuda)). Not measured:
a multi-threaded CPU engine (the reference is single-threaded by design) and the older GTX 1660 card
([benchmarks](../model/benchmarks.md#speed-cpu-versus-cuda)). One command reproduces both tables:
`python sim/bench/run_benchmarks.py --build sim/build-cuda`.

## 5. Data and licences

Every dataset is listed with its licence and status in [`docs/data/sources.md`](../data/sources.md).
Attribution text is in [`docs/data/ATTRIBUTION.md`](../data/ATTRIBUTION.md).

| ID | Dataset | Use | Licence |
|----|---------|-----|---------|
| S0 | Synthetic landscape (generated by the project) | Tests and first demo | GPL-3.0-or-later |
| D1 | Copernicus DEM GLO-30, public instance | Elevation and slope | Copernicus WorldDEM-30 "Full, Free & Open" licence |
| D2 | Copernicus Global Land Service Land Cover 100 m, collection 3, epoch 2019 (v3.0.1) | Fuel classes | **CC BY 4.0** |

**The real landscape: Kresna Gorge.** One real tile is built from D1 and D2 by a reproducible script,
centred at 41.8 N, 23.15 E, in UTM zone 34N (EPSG:32634), 512 × 512 cells of 30 m
([tile manifest](../../data/landscapes/kresna/manifest.json)). The source files are pinned by SHA-256
in [`data/manifest.json`](../../data/manifest.json), so a changed source stops the build
([scripts README](../../scripts/data/README.md#make_bulgaria_landscapepy-t-008-sources-d1-and-d2)).
Elevation is resampled bilinearly. Land cover is resampled by nearest neighbour, so the fuel map has
an effective resolution of about 100 m, not 30 m ([sources](../data/sources.md#resampling-real-landscapes)).
The land-cover to fuel-class table is an **assumption**: no verified fuel map for Bulgaria is
available ([sources](../data/sources.md#land-cover-to-fuel-classes-assumption)).

**Required attribution** (exact text from [`docs/data/ATTRIBUTION.md`](../data/ATTRIBUTION.md)):

> Elevation: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and
> Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.
> Land cover: Copernicus Global Land Service, Land Cover 100 m, collection 3, epoch 2019 (v3.0.1),
> Buchhorn et al., doi:10.5281/zenodo.3939050, CC BY 4.0.

Land cover, CC BY 4.0, full citation as the dataset record gives it
([ATTRIBUTION.md](../data/ATTRIBUTION.md#copernicus-land-cover)):

> Buchhorn, M., Smets, B., Bertels, L., De Roo, B., Lesiv, M., Tsendbazar, N.-E., Herold, M. and
> Fritz, S. (2020). Copernicus Global Land Service: Land Cover 100m: collection 3: epoch 2019: Globe
> (Version V3.0.1). Zenodo. doi:10.5281/zenodo.3939050

Weather data (Open-Meteo, D4) is listed for context only. The model uses a wind set by the user, not
historical or live weather ([sources](../data/sources.md)).

## 6. Validation status

**Not yet done.** No comparison with an observed fire has been made, so no accuracy figure exists, and
every output must be presented as an unvalidated educational estimate.

The planned case is the Kresna Gorge fire of August 2017, about 2,199 ha per Gikov and Dimitrov
(2019) ([model specification](../model/spread-model.md#validation-planned-not-in-mvp)). The planned
measure is the overlap (Jaccard index) between the area above a probability threshold and the
observed burned area. The task (T-011) waits on a maintainer decision (M-09) about the observed
perimeter, which has no verified source yet ([sources](../data/sources.md), row D5).

**[TODO]** Replace this section with the T-011 result, or with the documented reason it was cut.

## 7. How to run it

The full steps are in each module's README. In short:

1. **Engine:** build with CMake and run the tests ([sim README](../../sim/README.md#build-and-test)).
   The CUDA engine is an optional build ([sim README](../../sim/README.md#cuda-build-optional)).
2. **Landscapes:** the 64 × 64 test landscape is committed. Generate the 512 × 512 synthetic landscape
   and build the Kresna tile with the scripts in [`scripts/data/`](../../scripts/data/README.md).
3. **API and worker:** PostgreSQL 16, then the API server and the worker, with environment variables
   pointing at the engine, the model file and the landscapes ([API README](../../api/README.md#setup-and-run)).
4. **Web:** `npm ci` then `npm run dev` in `web/`, and point it at the API
   ([web README](../../web/README.md#run)).
5. **One engine run by hand:** `wildfire-sim run --config config/spread_model.yaml --request <request.json>
   --landscape <dir> --out <empty dir>` ([engine contract](../engine-interface.md#invocation)).

**[TODO]** Replace with the hosted demo address and the operator runbook once deployment
(T-014) is done ([runbook](../runbook.md)).

## 8. Future work

- **Validation** against the Kresna 2017 fire (T-011), and calibration of the parameters if it shows
  a clear bias. Calibration would replace the provisional values in section 2.
- **Weather:** wind that varies over time from historical or forecast data (Open-Meteo is already
  listed as a source), and fuel moisture per cell instead of one constant.
- **Physics:** spotting, crown fire, and wind adjusted to terrain.
- **Fuel map:** a verified Bulgarian fuel-model map instead of the land-cover table.
- **Coverage:** more Bulgarian tiles beyond Kresna.
- **Engine:** run the CUDA build on the older GTX 1660 card, and register a GPU runner so the GPU
  tests run automatically in CI.

## Sources for this report

Model: [`docs/model/spread-model.md`](../model/spread-model.md),
[`config/spread_model.yaml`](../../config/spread_model.yaml). Measurements:
[`docs/model/benchmarks.md`](../model/benchmarks.md). Data: [`docs/data/sources.md`](../data/sources.md),
[`docs/data/ATTRIBUTION.md`](../data/ATTRIBUTION.md). Decisions: [`docs/decisions/`](../decisions/).
Contracts: [`docs/engine-interface.md`](../engine-interface.md), [`docs/api.md`](../api.md).
Literature: Gikov and Dimitrov (2019), doi:10.3897/jbgs.2019.40.2, as listed in
[`ATTRIBUTION.md`](../data/ATTRIBUTION.md#literature-cited).
