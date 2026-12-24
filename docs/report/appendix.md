# WildfireBG: report appendix

> **Model.** The model, parameters and results here are those of model 0.3-provisional, now kept in
> [`config/spread_model-0.3.yaml`](../../config/spread_model-0.3.yaml). The comparison of the two
> engines (speed and equality), the web app timings and the eleven planned Kresna runs were measured on
> 0.2-provisional, which gives the same results ([parameter
> history](../model/spread-model.md#parameter-history)). Since 24 December 2026 the live model is
> 0.4-calibrated ([`calibration.md`](../model/calibration.md)); this text is not yet updated.
>
> This appendix holds the extended explanations and evidence behind the [report](report.md). The same
> rule applies here: every number is copied from a file in the repository and links to it, and computed
> values say so.

Sections A to E follow the numbering of the report: A extends section 2, B section 3, C section 4,
D section 5, and E section 6.

## A. The model in detail

**Order within a step.** One step has two phases, in this order
([step rule](../model/spread-model.md#step-rule)):

1. Every burning cell counts down by one. A cell that reaches zero is burned out and cannot ignite
   again.
2. Every cell that is still burning tries to ignite each of its 8 neighbours that is unburned. Each
   try succeeds or fails at random.

New ignitions take effect at the end of the step, so fire cannot chain across several cells within
one step. Because the countdown comes first, a cell whose fuel class has `burn_steps` = *b* can try
to spread in *b* − 1 steps. A cell with *b* = 1 would burn out without spreading. The engine test
`StepRule.CountdownRunsBeforeSpread` in [`sim/tests/test_engine.cpp`](../../sim/tests/test_engine.cpp)
checks exactly this.

**Terms in the formula.** *V* is the wind speed, θ is the angle between the direction the wind blows
toward and the direction from *i* to *j*, and *s* is the slope from *i* up (or down) to *j*. Slopes
steeper than 60° are treated as 60°. The engines compute `tan s` directly as rise over run, which equals
the specification's `tan(atan(rise / run))` and avoids two extra functions that could round
differently on the CPU and the GPU ([`sim/include/wildfire/model.hpp`](../../sim/include/wildfire/model.hpp)).
`fuel_moisture_fraction` is not a moisture content, despite its name: it is one dimensionless multiplier
applied to every base probability ([config](../../config/spread_model.yaml)).

**Fuel classes** ([`config/spread_model.yaml`](../../config/spread_model.yaml)):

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

**Why repeatable random draws matter.** Each draw is computed from the seed, the member, the step, the
burning cell and the neighbour, and from nothing else
([randomness](../model/spread-model.md#randomness-and-reproducibility),
[ADR-0013](../decisions/ADR-0013-counter-based-rng.md)). This matters for three reasons:

- **Reproducibility.** The API chooses a new seed for each run and returns it
  ([API contract](../api.md#post-v1runs)). The seed is recorded in `run_manifest.json`, so any run can be
  repeated exactly. With the same engine version, model file, landscape, request and seed, the CPU
  engine writes a byte-identical result on the same compiler and platform, and this is a tested
  property ([engine contract](../engine-interface.md#determinism-guarantee)).
- **Order does not matter.** Burning cells may be visited in any order, so thousands of GPU threads can
  work at once and still draw exactly the numbers the CPU draws (part C).
- **Cell-by-cell comparison.** Because both engines use identical random numbers, their maps can be
  compared cell by cell instead of only on average.

**Why a step is not a calibrated unit of time.** The config file names a 12-second step (`time_step_s`,
the median that one published grass model implies at wind of 3 to 12 m/s; ADR-0023), but the engine only
reads and validates that value. No formula uses it, and the probabilities were not fitted
to real spread rates ([config](../../config/spread_model.yaml), [`sim/src/config.cpp`](../../sim/src/config.cpp)). The app shows the time only as an approximation, next
to the step. The time scale is a rough estimate from one grass-fire model at wind of 3 to 12 m/s, good to about a factor of two. Forest has not been checked; for Kresna Gorge it is far too short, because the real fire lasted days.

## B. Architecture in detail

Text version of Figure 1, adapted from [`docs/architecture.md`](../architecture.md):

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

**Overlay placement.** The overlay is placed without rotation from the tile's north-west corner. The
Kresna tile's UTM grid is about 1.4° from true north, so placement can be off by up to a few hundred
metres at the far edges ([known limit](../demo/README.md#known-limit-seen-in-b)).

## C. CPU and GPU in detail

**How the GPU engine works.** In the CUDA engine, one GPU thread handles one burning cell of one
member. All members of a batch advance together, one step per kernel launch, and the batch size is set
by free GPU memory ([sim README](../../sim/README.md#cuda-engine)). When two threads ignite the same cell
in a step, an atomic operation lets exactly one of them record it. Ignition is the union of independent
tries, so the result does not depend on which thread wins.

**How the two engines are kept identical.** The model formulae live in one header that both engines
compile ([`model.hpp`](../../sim/include/wildfire/model.hpp)). The wind, distance and fuel tables are
computed once on the CPU and copied to the GPU. Because the draws are counter-based, the GPU draws
exactly the same numbers as the CPU, whatever order the threads run in
([ADR-0013](../decisions/ADR-0013-counter-based-rng.md)). The GPU build turns off fused multiply-add,
so its arithmetic rounds like the CPU's ([benchmarks](../model/benchmarks.md#environment)).

**Why the tolerance is not zero.** The specification allows up to 0.01 per cell, because `exp` could in
principle round differently on the two devices for a draw that lies within one rounding error of its
probability. That did not happen in any recorded run
([benchmarks](../model/benchmarks.md#equivalence-cpu-versus-cuda)).

**Scope of the equivalence result.** The runs used two GPUs. The first is the RTX 5050 Laptop GPU on
the maintainer's laptop (`sm_120`, Windows 11, CUDA 13.5, MSVC). The second is a GTX 1660 on a Linux
machine (`sm_75`, CUDA 12.9, GCC 13.3), checked on 12 November 2026 with
`scripts/dev/gpu_check_sm75.sh`: 17 of 17 GPU tests passed and all 15 runs matched the CPU exactly
([benchmarks](../model/benchmarks.md#second-gpu-gtx-1660-sm_75)). Only the laptop runs the GPU tests in CI, on a
self-hosted runner, after a merge to `main` that changes an engine input
([runbook](../runbook.md#gpu-tests-in-ci)). The GTX 1660 check is run by hand.

**Three kinds of time.** They must not be mixed:

| Measure | What it includes | Source |
|---------|------------------|--------|
| Engine benchmark | The full command-line pipeline, run by `wildfire-bench`: load and validate inputs, simulate, write the output files. For CUDA it includes device set-up. | [benchmarks](../model/benchmarks.md#speed-cpu-versus-cuda) |
| Engine time in a run (`runtime_ms`) | The ensemble simulation only, as recorded in each `run_manifest.json`. For CUDA it includes device set-up and copies. | [`sim/src/cli.cpp`](../../sim/src/cli.cpp), [demo evidence](../demo/README.md) |
| Browser wall time | From the click on "Run simulation" until the overlay has loaded: queueing, the worker, the engine, polling and drawing. | [demo evidence](../demo/README.md#runs) |

**Benchmark conditions** ([environment](../model/benchmarks.md#environment)): seed 42, ignition at the
centre, wind toward 225°, median of 5 runs, Windows 11, measured on 9 November 2026. CPU times on this
laptop vary by up to about 20 % between sessions, depending on power and thermal state. The GTX 1660
was measured separately on 12 November 2026, against one thread of an Intel Core i5-9400F: 17.2 to
19.9 times faster ([benchmarks](../model/benchmarks.md#second-gpu-gtx-1660-sm_75)). That ratio is against a
different, slower CPU thread and must not be compared with the laptop's. One command reproduces the
benchmark and equivalence tables:
`python sim/bench/run_benchmarks.py --build sim/build-cuda`
([benchmarks](../model/benchmarks.md#speed-cpu-versus-cuda)).

**In the web app** (rows copied from the [device-selection record](../demo/README.md#device-selection-wil-29)).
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

## D. Data in detail

**What is observed and what is assumed.**

| Input | Where it comes from | Status |
|-------|---------------------|--------|
| Elevation, and from it the slope between neighbouring cells | Copernicus DEM (D1), a measured elevation model | Observed data, resampled from about 30 m to the 30 m UTM grid |
| Land-cover class of each cell | Copernicus land cover (D2), classified from satellite images for 2019 | Observed product, effective resolution about 100 m, two years after the 2017 fire |
| Fuel class of each cell | The project's land-cover to fuel table | **Assumption** |
| Base ignition probability and burn steps per fuel class | `config/spread_model.yaml` | **Assumption**, provisional, not calibrated |
| Wind | Set by the user, one constant speed and direction | **Scenario**, not observed weather |
| Fuel moisture | One constant multiplier for the whole map | **Assumption** |

Sources: [`docs/data/sources.md`](../data/sources.md),
[tile manifest](../../data/landscapes/kresna/manifest.json).

**What the real terrain adds.** On the synthetic landscape the hills and fuels are invented. On the
Kresna tile, slope comes from real Bulgarian elevation, so the model spreads fire more readily up the
real gorge sides and less readily down them. Fuel classes follow the mapped forest, shrub, grassland
and cropland, and cells mapped as urban, bare ground or water never ignite. In the recorded Kresna run,
the east edge of the high-probability area follows the Struma valley, where the land cover is mostly
non-forest ([demo evidence](../demo/README.md#known-limit-seen-in-b)). Real terrain makes the result
*geographically meaningful* to look at. It does not make it *validated*: the fuel table, the parameters
and the wind are still assumptions.

**Source pinning.** The source files are pinned by SHA-256 in [`data/manifest.json`](../../data/manifest.json),
so a changed source stops the build
([scripts README](../../scripts/data/README.md#make_bulgaria_landscapepy-t-008-sources-d1-and-d2)).
The tile covers 512 × 30 m = 15.36 km on each side ([tile manifest](../../data/landscapes/kresna/manifest.json)).

**Land cover, full citation** as the dataset record gives it, CC BY 4.0
([ATTRIBUTION.md](../data/ATTRIBUTION.md#copernicus-land-cover)):

> Buchhorn, M., Smets, B., Bertels, L., De Roo, B., Lesiv, M., Tsendbazar, N.-E., Herold, M. and
> Fritz, S. (2020). Copernicus Global Land Service: Land Cover 100m: collection 3: epoch 2019: Globe
> (Version V3.0.1). Zenodo. doi:10.5281/zenodo.3939050

## E. What has been checked, and what has not

| Question | Status | Evidence |
|----------|--------|----------|
| Does the engine follow the written step rule and formulae? | Checked by unit tests | [`sim/tests/`](../../sim/tests/) |
| Is a run repeatable from its seed? | Checked: the CPU result is byte-identical | [engine contract](../engine-interface.md#determinism-guarantee) |
| Does the GPU engine compute the same model as the CPU? | Checked: identical in 15 recorded runs on each of two GPUs (RTX 5050, GTX 1660) | Report section 4 |
| Do wind and slope push the fire the expected way? | Checked in direction only: tests `Ensemble.WindPushesFireDownwind` and `Ensemble.SlopePushesFireUphill`, and a measured shift of the burn-probability centre downwind on flat grass | [`sim/tests/test_engine.cpp`](../../sim/tests/test_engine.cpp), [parameter history](../model/spread-model.md#parameter-history) |
| Are the parameters right for Bulgarian fuels? | **Not checked.** Chosen for a readable demonstration | Report section 2 |
| Is the land-cover to fuel table right? | **Not checked** | Report section 5 |
| Does a burn-probability map match a real fire's burned area? | **Compared once, and it does not match.** Against the observed Kresna 2017 area (2,175.6 ha) the Jaccard index is 0.00 for the primary run and 0.11 at best of eleven. This is a poor comparison, not a successful validation, and it cannot say whether the model or the assumed ignition and wind are at fault | Report section 6, [validation](../model/validation.md), [sources row D5](../data/sources.md) |
| How long in real time does a step last? | **About 12 s, rough to a factor of two**, from one grass model at wind of 3 to 12 m/s. Not calibrated; not checked for forest | Part A, ADR-0023 |
