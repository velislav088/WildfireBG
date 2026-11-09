# WildfireBG: project report (draft)

> **Draft status (T-022, Linear WIL-40).** Structure and content are in place. The **length and
> format are not tuned yet**: they wait on the reglament decision M-08 (WIL-41). Until then the target
> stays "about 5 pages" from the issue, and no section has been cut or padded to fit a page count.
> Open items are marked **[TODO]**. The fact review of 9 November 2026 added explanations and
> evidence, so the body is now longer than 5 pages. It will be cut once M-08 fixes the length.
>
> **Still needed from the maintainer:**
>
> 1. **M-08 (WIL-41):** maximum length, required sections, file format, language (Bulgarian or English)
>    and where the report is submitted, each quoted from the reglament or an organiser's reply.
> 2. **M-09 (WIL-42), by 26 November:** "go" with a source and licence for the observed Kresna 2017
>    perimeter, or "cut" with the reason. This decides section 6.
> 3. **T-014 (WIL-39):** the public address, once the deployment is live and checked. This decides
>    section 7.
> 4. **WIL-40 acceptance:** one read-through, marking every sentence you cannot explain. These marks
>    become the Q&A preparation (T-026).
>
> **Rule for this document:** every number is copied from a file in the repository and links to it.
> No number is written from memory. When a source changes, update the number from the source. A few
> numbers are computed from copied values (the fuel table's last two columns, the worked example in
> section 2, the 15.36 km tile width). The text says so where they appear.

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

**State and steps.** The landscape is a grid of square cells (30 m on the real tile). Each cell is
unburned, burning (with a countdown) or burned. One step has two phases, in this order
([step rule](../model/spread-model.md#step-rule)):

1. Every burning cell counts down by one. A cell that reaches zero is burned out and cannot ignite
   again.
2. Every cell that is still burning tries to ignite each of its 8 neighbours that is unburned. Each
   try succeeds or fails at random, with the probability below.

New ignitions take effect at the end of the step, so fire cannot chain across several cells within
one step. Because the countdown comes first, a cell whose fuel class has `burn_steps` = *b* can try
to spread in *b* − 1 steps. A cell with *b* = 1 would burn out without spreading. The engine test
`StepRule.CountdownRunsBeforeSpread` in [`sim/tests/test_engine.cpp`](../../sim/tests/test_engine.cpp)
checks exactly this.

**Ignition probability** from burning cell *i* to neighbour *j*
([model specification](../model/spread-model.md)):

```
p_ij = clamp( base[fuel(j)] × f_moisture × W(θ_ij) × S(s_ij), 0, max_ignition_probability )
W(θ) = exp( wind_coefficient × V × cos θ )      wind toward the neighbour raises p
S(s) = exp( slope_coefficient × tan s )         uphill raises p, downhill lowers it
```

Here *V* is the wind speed, θ is the angle between the direction the wind blows toward and the
direction from *i* to *j*, and *s* is the slope from *i* up (or down) to *j*. Slopes steeper than 60°
are treated as 60°. The engines compute `tan s` directly as rise over run, which equals the
specification's `tan(atan(rise / run))` and avoids two extra functions that could round differently on
the CPU and the GPU ([`sim/include/wildfire/model.hpp`](../../sim/include/wildfire/model.hpp)).

**Parameters** come from one file, [`config/spread_model.yaml`](../../config/spread_model.yaml),
model version `0.2-provisional`: `wind_coefficient` 0.07 per m/s, `slope_coefficient` 1.5,
`max_ignition_probability` 0.95 and `fuel_moisture_fraction` 0.30. Despite its name,
`fuel_moisture_fraction` is not a moisture content: it is one dimensionless multiplier applied to every
base probability. Why it is 0.30, and what changed from 0.10, is recorded in the
[parameter history](../model/spread-model.md#parameter-history). The five fuel classes:

| Code | Fuel class | `base_ignition` | `burn_steps` | base × 0.30 (flat, calm) | Steps in which a cell can spread |
|------|------------|-----------------|--------------|--------------------------|----------------------------------|
| 0 | non-burnable | 0.0 | 0 | 0 (never ignites) | 0 |
| 1 | grass | 0.45 | 3 | 0.135 | 2 |
| 2 | shrub | 0.30 | 5 | 0.09 | 4 |
| 3 | forest | 0.20 | 8 | 0.06 | 7 |
| 4 | low cropland | 0.15 | 2 | 0.045 | 1 |

The first three numeric columns are copied from the config file. The last two are computed from them:
`base_ignition × fuel_moisture_fraction`, and `burn_steps` − 1.

**A worked example** (computed from the config values). A grass neighbour on flat ground has
p = 0.135 per step in calm air. With a 6 m/s wind blowing straight toward it, W = exp(0.07 × 6) ≈ 1.52,
so p ≈ 0.21. Straight against the wind, W ≈ 0.66 and p ≈ 0.09. If the downwind neighbour is also
uphill on a slope of 0.5 m per m, S = exp(1.5 × 0.5) ≈ 2.12 and p ≈ 0.43. The 0.95 cap stops any
single try from becoming certain.

**One simulation and an ensemble.** One simulation, called an ensemble *member*, plays out one possible
fire: at every try, a random number decides whether the neighbour ignites. Run it again with other
random numbers and the fire takes a different shape. One member therefore says little on its own. A
run simulates many independent members from the same ignition point and wind (500 in the web app,
[demo evidence](../demo/README.md)) and counts, for each cell, in how many members it burned
([output definition](../model/spread-model.md#output)):

```
burn_probability(cell) = (number of members in which the cell burned) / (number of members)
```

If a cell burned in 350 of 500 members, its burn probability is 0.70. The ignition cell counts as
burned in every member, so its value is 1. The map is therefore a frequency over model runs. It shows
how likely a cell is to burn **under this model and these assumptions**, not how likely it is to burn
in reality.

**Random draws that can be repeated.** The draws are *counter-based*
([ADR-0013](../decisions/ADR-0013-counter-based-rng.md)): the random number for one try is computed from
the seed, the member, the step, the burning cell and the neighbour, and from nothing else
([randomness](../model/spread-model.md#randomness-and-reproducibility)). It does not depend on any
earlier draw. This matters for three reasons:

- **Reproducibility.** The API chooses a new seed for each run and returns it
  ([API contract](../api.md#post-v1runs)). The seed is recorded in `run_manifest.json`, so any run can be
  repeated exactly. With the same engine version, model file, landscape, request and seed, the CPU
  engine writes a byte-identical result on the same compiler and platform, and this is a tested
  property ([engine contract](../engine-interface.md#determinism-guarantee)).
- **Order does not matter.** Burning cells may be visited in any order, so thousands of GPU threads can
  work at once and still draw exactly the numbers the CPU draws (section 4).
- **Cell-by-cell comparison.** Because both engines use identical random numbers, their maps can be
  compared cell by cell instead of only on average.

**Limits, stated plainly** ([model specification](../model/spread-model.md#known-limitations)):

- **Parameters are provisional and uncalibrated.** They were chosen so the demonstration is readable,
  not fitted to observed fires. Changing them changes the results.
- **One fire for validation, and it is not done yet** (section 6).
- **No live weather.** Wind is one constant speed and direction set by the user. There is no wind
  over terrain, no weather time series and no fuel moisture per cell.
- **A step is not a calibrated unit of time.** The config file names a 60-second step
  (`time_step_s`), but the engine only reads and validates that value. No formula uses it, and the
  probabilities were not fitted to real spread rates. "400 steps" must therefore not be read as a
  number of hours ([config](../../config/spread_model.yaml), [`sim/src/config.cpp`](../../sim/src/config.cpp)).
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
API server serves. The worker passes `--device cpu` or `--device cuda` according to the operator's
device policy (section 4). Text version above, adapted from [`docs/architecture.md`](../architecture.md).*

- **Engine (`sim/`, C++17).** A command-line program, `wildfire-sim run`. It reads a request, the
  model parameters and a landscape, and writes `burn_probability.tif` and a `run_manifest.json`
  that records everything needed to reproduce the run. Its interface, inputs, outputs and exit codes
  are fixed in the [engine contract](../engine-interface.md).
- **API (`api/`, Python and FastAPI).** It validates requests, converts the clicked point to a grid
  cell, chooses the seed, and queues the run in PostgreSQL. A separate worker process claims the run,
  starts the engine as a subprocess, and records the result, which the API server then serves
  ([API contract](../api.md), [API README](../../api/README.md)).
- **Web (`web/`, React, Vite, Leaflet).** The map, the wind controls, polling, and the probability
  overlay. All interface text goes through translation keys, so a Bulgarian interface can be added
  ([web README](../../web/README.md), [ADR-0005](../decisions/ADR-0005-english-repository-and-i18n-ui.md)).

![Figure 2: burn-probability overlay on the Kresna tile](figures/figure-2-overlay.png)

*Figure 2. Burn probability on the Kresna Gorge tile in the web app: 500 members, CPU engine, wind
6 m/s toward 225° (south-west), ignition in forest near the tile centre (white ring). Yellow is
near 100 %, purple near 0 %, and cells that never burned are transparent. Run
`run_735b542547d9461e977e184c955af621`, 6.9 s in the engine, recorded on 9 November 2026
([demo evidence](../demo/README.md)). The overlay is placed without rotation from the tile's north-west
corner. The tile's UTM grid is about 1.4° from true north, so placement can be off by up to a few
hundred metres at the far edges ([known limit](../demo/README.md#known-limit-seen-in-b)). Map tiles
© OpenStreetMap contributors.*

## 4. CPU and GPU: design and equivalence

**Why a CPU reference first.** A parallel, random GPU kernel is hard to debug without a known-correct
answer. The CPU engine was built first as the ground truth, and the CUDA engine is judged against
it ([ADR-0008](../decisions/ADR-0008-cpu-reference-before-cuda.md)).

**Why the GPU is faster for this model.** The work is many small, independent, identical tasks. The
500 members never interact, and within one step every burning cell does the same short calculation
for its 8 neighbours. A CPU core does these one after another. A GPU runs thousands of threads at once.
In the CUDA engine, one GPU thread handles one burning cell of one member. All members of a batch
advance together, one step per kernel launch, and the batch size is set by free GPU memory
([sim README](../../sim/README.md#cuda-engine)). When two threads ignite the same cell in a step, an
atomic operation lets exactly one of them record it. Ignition is the union of independent tries, so the
result does not depend on which thread wins.

**How the two engines are kept identical.** The model formulae live in one header that both engines
compile ([`model.hpp`](../../sim/include/wildfire/model.hpp)). The wind, distance and fuel tables are
computed once on the CPU and copied to the GPU. Because the draws are counter-based (section 2), the GPU
draws exactly the same numbers as the CPU, whatever order the threads run in
([ADR-0013](../decisions/ADR-0013-counter-based-rng.md)). The GPU build turns off fused multiply-add,
so its arithmetic rounds like the CPU's ([benchmarks](../model/benchmarks.md#environment)).

**Choosing the device.** The engine takes `--device cpu|cuda`, and `cpu` is the default
([engine contract](../engine-interface.md#invocation)). In the web app the person clicking the map does
not choose. The operator sets `WILDFIRE_ENGINE_DEVICE` for the API and worker
([ADR-0015](../decisions/ADR-0015-api-engine-device.md), [runbook](../runbook.md#choose-the-engine-device)):

- `cpu` (default): always the CPU reference.
- `cuda`: always the GPU. With no CUDA device or a CPU-only build, the run fails. It never falls back.
- `auto`: tries the GPU, and reruns on the CPU only when the engine reports that CUDA is unavailable.
  The worker logs the warning `engine_cpu_fallback`.

The device actually used is recorded in `run_manifest.json` and returned as `device` on the run
([API contract](../api.md#get-v1runsid)), so a fallback is visible.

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

In all 15 recorded runs (five scenarios × three seeds) the two engines produced identical maps. The
specification allows up to 0.01 per cell, because `exp` could in principle round differently on the
two devices for a draw that lies within one rounding error of its probability. That did not happen in
any recorded run. The test can detect a difference: a deliberate 5 % change to the GPU wind factor
made it fail with differences of 0.16 to 0.23
([benchmarks](../model/benchmarks.md#equivalence-cpu-versus-cuda)).

Scope of this result: the runs used one GPU, the RTX 5050 Laptop GPU, on the maintainer's laptop. The
`sm_75` code for the older GTX 1660 is compiled but has not been run. The GPU tests do not yet run
automatically in CI: the job waits for a registered self-hosted runner
([runbook](../runbook.md#gpu-tests-in-ci)).

**What equivalence does and does not show.** Equivalence shows that the fast GPU engine computes
*the same model* as the slower, simpler CPU engine. It says nothing about whether the model matches
real fires. Two engines that agree perfectly can still both be wrong about Kresna in 2017. That
question belongs to validation (section 6), which has not been done.

**Speed.** Three different times appear in this project, and they must not be mixed:

| Measure | What it includes | Source |
|---------|------------------|--------|
| Engine benchmark | The full command-line pipeline, run by `wildfire-bench`: load and validate inputs, simulate, write the output files. For CUDA it includes device set-up. | [benchmarks](../model/benchmarks.md#speed-cpu-versus-cuda) |
| Engine time in a run (`runtime_ms`) | The ensemble simulation only, as recorded in each `run_manifest.json`. For CUDA it includes device set-up and copies. | [`sim/src/cli.cpp`](../../sim/src/cli.cpp), [demo evidence](../demo/README.md) |
| Browser wall time | From the click on "Run simulation" until the overlay has loaded: queueing, the worker, the engine, polling and drawing. | [demo evidence](../demo/README.md#runs) |

*Engine benchmark* (table copied unchanged from [`docs/model/benchmarks.md`](../model/benchmarks.md#speed-cpu-versus-cuda)).
512 × 512 cells of 30 m, 500 members, 400 steps, seed 42, ignition at the centre, wind toward 225°,
median of 5 runs. NVIDIA GeForce RTX 5050 Laptop GPU, driver 621.14, CUDA 13.5, against one thread of an
AMD Ryzen 7 260, on Windows 11, measured on 9 November 2026 ([environment](../model/benchmarks.md#environment)):

| Landscape | Wind | CPU, one thread | CUDA (RTX 5050) | Speed-up |
|-----------|------|-----------------|-----------------|----------|
| generated (sum of sines, `wildfire-bench` default) | 6 m/s | 4.61 s | 0.347 s | **13.3×** |
| generated (sum of sines) | 0 m/s | 3.30 s | 0.276 s | **11.9×** |
| `synthetic-01` (T-004, seed 7) | 6 m/s | 5.15 s | 0.383 s | **13.4×** |
| `synthetic-01` (T-004, seed 7) | 0 m/s | 2.01 s | 0.205 s | **9.8×** |

The target was 5× or more ([benchmarks](../model/benchmarks.md#speed-cpu-versus-cuda)). The comparison
is against **one** CPU thread, because the reference engine is single-threaded by design. A
multi-threaded CPU engine would narrow the gap; it was not built or measured. The older GTX 1660 card
was not measured either. CPU times on this laptop vary by up to about 20 % between sessions,
depending on power and thermal state ([benchmarks](../model/benchmarks.md#speed-cpu-versus-cuda)). One
command reproduces both tables: `python sim/bench/run_benchmarks.py --build sim/build-cuda`.

*In the web app* (rows copied from the [device-selection record](../demo/README.md#device-selection-wil-29)).
Kresna tile, forest ignition near the centre, 500 members, wind 6 m/s toward 225°, same CUDA build of
the engine, 9 November 2026:

| Policy | Device reported | Wall time | Engine time |
|---|---|---|---|
| `cuda` | `cuda:NVIDIA GeForce RTX 5050 Laptop GPU` | 4.4 s | 1.26 s |
| `cpu` | `cpu` | 8.5 s | 6.95 s |

On this scenario the GPU engine is about 5.5 times faster than the CPU engine, and the person at the
browser waits about half as long, because queueing, polling and drawing add a few seconds whatever the
device. This speed-up is smaller than in the benchmark table, which used other landscapes and ignition
points and timed a different span. The two sets of figures are not directly comparable, and the
benchmark figures should not be quoted as the speed-up a user sees.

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
available ([sources](../data/sources.md#land-cover-to-fuel-classes-assumption)). The tile covers
512 × 30 m = 15.36 km on each side.

**What is observed and what is assumed.**

| Input | Where it comes from | Status |
|-------|---------------------|--------|
| Elevation, and from it the slope between neighbouring cells | Copernicus DEM (D1), a measured elevation model | Observed data, resampled from about 30 m to the 30 m UTM grid |
| Land-cover class of each cell | Copernicus land cover (D2), classified from satellite images for 2019 | Observed product, effective resolution about 100 m, two years after the 2017 fire |
| Fuel class of each cell | The project's land-cover to fuel table | **Assumption** |
| Base ignition probability and burn steps per fuel class | `config/spread_model.yaml` | **Assumption**, provisional, not calibrated |
| Wind | Set by the user, one constant speed and direction | **Scenario**, not observed weather |
| Fuel moisture | One constant multiplier for the whole map | **Assumption** |

**What the real terrain adds.** On the synthetic landscape the hills and fuels are invented. On the
Kresna tile, slope comes from real Bulgarian elevation, so the model spreads fire more readily up the
real gorge sides and less readily down them. Fuel classes follow the mapped forest, shrub, grassland
and cropland, and cells mapped as urban, bare ground or water never ignite. In the recorded Kresna run,
the east edge of the high-probability area follows the Struma valley, where the land cover is mostly
non-forest
([demo evidence](../demo/README.md#known-limit-seen-in-b)). Real terrain makes the result
*geographically meaningful* to look at. It does not make it *validated*: the fuel table, the parameters
and the wind are still assumptions.

**Required attribution.** This is the app footer text, quoted exactly from
[`docs/data/ATTRIBUTION.md`](../data/ATTRIBUTION.md#text-for-the-app-footer). Open-Meteo is credited
there although the model does not use its data (see below).

> Elevation: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and
> Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.
> Land cover: Copernicus Global Land Service, Land Cover 100 m, collection 3, epoch 2019 (v3.0.1),
> Buchhorn et al., doi:10.5281/zenodo.3939050, CC BY 4.0.
> Weather context: Open-Meteo (CC BY 4.0), https://open-meteo.com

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

**What has been checked, and what has not.**

| Question | Status | Evidence |
|----------|--------|----------|
| Does the engine follow the written step rule and formulae? | Checked by unit tests | [`sim/tests/`](../../sim/tests/) |
| Is a run repeatable from its seed? | Checked: the CPU result is byte-identical | [engine contract](../engine-interface.md#determinism-guarantee) |
| Does the GPU engine compute the same model as the CPU? | Checked: identical in 15 recorded runs on one GPU | Section 4 |
| Do wind and slope push the fire the expected way? | Checked in direction only: tests `Ensemble.WindPushesFireDownwind` and `Ensemble.SlopePushesFireUphill`, and a measured shift of the burn-probability centre downwind on flat grass | [`sim/tests/test_engine.cpp`](../../sim/tests/test_engine.cpp), [parameter history](../model/spread-model.md#parameter-history) |
| Are the parameters right for Bulgarian fuels? | **Not checked.** Chosen for a readable demonstration | Section 2 |
| Is the land-cover to fuel table right? | **Not checked** | Section 5 |
| Does a burn-probability map match a real fire's burned area? | **Not checked.** No observed perimeter yet | This section |
| How long in real time does a step last? | **Not defined.** Not calibrated | Section 2 |

**[TODO]** Replace this section with the T-011 result, or with the documented reason it was cut. Needed
from the maintainer first: the M-09 decision (Linear WIL-42, due 26 November) with either a source and
licence for the observed Kresna 2017 perimeter ("go") or the reason it is not available ("cut"). Until
then, this report quotes no accuracy figure.

## 7. How to run it

The demo runs locally with one command. The full steps are in the
[runbook](../runbook.md#run-the-demo-locally). In short:

1. **Prerequisites, once:** Python 3.12+, Node 20+, a C++ compiler, CMake and PostgreSQL 16. Install the
   API and web dependencies and build the engine with CMake
   ([runbook](../runbook.md#prerequisites-once-per-clean-checkout)). The CUDA engine is an optional build
   ([sim README](../../sim/README.md#cuda-build-optional)).
2. **Start:** `./scripts/dev/demo.ps1 start` on Windows, or `bash scripts/dev/demo.sh start` on Linux
   ([runbook](../runbook.md#linux-entry-point)). It generates the 512 × 512 synthetic landscape, starts a
   private PostgreSQL database, and starts the API server, the worker and the web app.
3. **Kresna tile (optional):** build it once with `scripts/data/make_bulgaria_landscape.py`
   ([runbook](../runbook.md#add-the-kresna-tile-optional)). After a restart it appears in the landscape
   menu.
4. **One engine run by hand:** `wildfire-sim run --config config/spread_model.yaml --request <request.json>
   --landscape <dir> --out <empty dir> [--device cpu|cuda]`
   ([engine contract](../engine-interface.md#invocation)).

There is no public deployment yet: the hosted service is task T-014, still to do. **[TODO]** Add the
hosted demo address once T-014 has deployed it and it has been checked.

## 8. Future work

- **Validation** against the Kresna 2017 fire (T-011), and calibration of the parameters if it shows
  a clear bias. Calibration would replace the provisional values in section 2.
- **Weather:** wind that varies over time from historical or forecast data (Open-Meteo is already
  listed as a source), and fuel moisture per cell instead of one constant.
- **Physics:** spotting, crown fire, and wind adjusted to terrain.
- **Fuel map:** a verified Bulgarian fuel-model map instead of the land-cover table.
- **Coverage:** more Bulgarian tiles beyond Kresna.
- **Map placement:** draw the overlay from the tile's exact projected bounds, so it lines up at the
  far edges as well (section 3, Figure 2).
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
