# Spread model specification

Status: model **0.4-calibrated** (config schema 2), with its parameters in `config/spread_model.yaml`
and its calibration in [`calibration.md`](calibration.md). Model 0.3-provisional (schema 1, provisional
and uncalibrated) is kept in `config/spread_model-0.3.yaml` for the engine tests and the records made
with it. This document specifies the model exactly so the CPU and CUDA engines implement the same
thing and so judges can read it.

## Scope

The model is a stochastic cellular automaton on a regular raster. It is an
educational approximation of surface fire spread. It is not Rothermel's model, not
FARSITE, and not an operational forecast. The report must say so.

## Inputs

- **Landscape:** grid of `rows × cols` cells, each `cell_size_m` metres square.
  - `elevation[r][c]`: metres.
  - `fuel[r][c]`: integer class code from `fuel_classes`.
- **Ignition cell** `(r0, c0)`.
- **Wind:** speed `V` (m/s), and direction `φ` (degrees clockwise from north, the direction the wind blows toward).
  With a wind series (request schema 2, ADR-0029), `V` and `φ` at step `t` are those of the last entry
  whose `from_min × 60 ≤ (t − 1) × time_step_s`; everything else in the step rule is unchanged.
- **Ensemble:** size `N`, seed `S`, step limit `T`.

## Cell states

Each cell is in one of three states: `unburned`, `burning` (with a countdown of
remaining steps), or `burned` (burnt out, cannot ignite again).

## Step rule

At each step `t = 1 … T`:

1. Every cell in state `burning` decrements its countdown. If the countdown reaches 0, it
   becomes `burned`.
2. For every `burning` cell `i` and each of its 8 neighbours `j` that is `unburned`:
   - Compute the ignition probability `p_ij` (below).
   - Draw `u ~ Uniform[0, 1)` from the run's RNG. If `u < p_ij`, mark `j` as newly ignited.
3. Newly ignited cells become `burning` with countdown `burn_steps[fuel(j)]`. They are
   applied at the end of the step, so spread does not chain within one step.
4. Stop when no cell is `burning`, or when `t = T`.

Consequences of this order:

- Because the countdown (1) runs before spread (2), a cell with `burn_steps` = *b* attempts spread
  in *b* − 1 steps. A class with `burn_steps` = 1 would burn out without spreading. The ignition
  cell follows the same rule. Tested by `StepRule.CountdownRunsBeforeSpread` in
  `sim/tests/test_engine.cpp`.
- In a schema 1 config a step has no calibrated duration. `time_step_s` in
  `config/spread_model-0.3.yaml` (12 since model 0.3-provisional, ADR-0023) is an approximate scale: the median step that one published grass-fire
  model implies at wind of 3 to 12 m/s, good to about a factor of two. `sim/src/config.cpp` reads and
  validates it (it must be > 0), but no spread formula uses it (a `wind_series` uses it only to find the
  step at which each entry starts), and the probabilities are not fitted to
  observed spread rates. The web app may show an approximate time, always with "≈" and next to the
  step; the engine and the API stay in steps. It is not checked for shrub or forest, and for the
  Kresna demo it is far too short (`plausibility.md`, ADR-0023).
- **Config schema 2 (ADR-0029, engine 0.3.0).** The config may instead give `step_s_per_m`, and a
  run's step is then `time_step_s = step_s_per_m × cell_size_m`, so a front that moves one cell
  per step has the same speed in metres per minute on any grid. The engine writes the run's
  `time_step_s`, the config's `time_basis` and `outside_calibrated_domain` into
  `run_manifest.json`. For a request with one constant `wind`, no formula reads the step: it only
  converts steps to time. With a `wind_series`, the step decides at which step each entry starts,
  so a different step can change the rasters. The calibrated
  schema 2 values are model `0.4-calibrated` (A1, `calibration.md`), the repository config since
  15 December 2026.

## Ignition probability

```
p_ij = clamp( base[fuel(j)] × f_moisture × W(θ_ij) × S(s_ij), 0, max_ignition_probability )

W(θ)   = exp( wind_coefficient[fuel(j)] × V × cos(θ) )
S(s)   = exp( slope_coefficient[fuel(j)] × tan(s) )
θ_ij   = angle between wind "toward" direction φ and the vector from i to j
s_ij   = atan( (elevation[j] − elevation[i]) / distance_ij )   (radians)
distance_ij = cell_size_m for orthogonal neighbours, cell_size_m × √2 for diagonal
f_moisture = fuel_moisture_fraction   (a dimensionless multiplier, not a moisture content)
```

Example: under 0.4-calibrated, grass on flat ground in calm air has p = 0.016 per step, and
about 0.13 with a 6 m/s wind blowing straight toward it (0.0158455, and 0.0158455 × exp(0.35 × 6)).

Notes:

- `fuel(j)` is the **target** cell's class. A non-burnable target has `base = 0`, so it never
  ignites.
- The wind coefficient is also the target class's (config schema 2, ADR-0029): a sheltered forest
  floor and open grass respond differently to the same 10 m wind. A schema 1 config has one
  coefficient, used for every class. Tested by `Ensemble.WindCoefficientIsThatOfTheTargetClass` and
  `Ensemble.SchemaTwoWithEqualCoefficientsMatchesSchemaOne`.
- The slope coefficient is the target class's too (config schema 2, ADR-0029 amendment 2): the
  published models give grass a slope effect that grows with steepness at any wind, and shrub,
  forest and cropland one that matters mostly in light wind, so one value cannot fit all classes.
  A schema 1 config has one coefficient, used for every class. Tested by
  `Ensemble.SlopeCoefficientIsThatOfTheTargetClass`.
- `cos(θ)` is computed with the unit vector from `i` to `j` and the unit vector toward `φ`.
  Calm air (`V = 0`) makes `W = 1`.
- `tan(s)` is bounded: slopes steeper than 60° are treated as 60° to avoid division blow-up.

## Randomness and reproducibility

Random draws are counter-based (ADR-0013). Each neighbour test gets its own draw, which is a
pure function of the request seed `S`, the member `k` (0 to `N−1`), the step `t`, the source
cell `i` and the neighbour `n`:

```
member_seed = derive_seed(S, k)     = mix64( S + (k + 1) × 0x9E3779B97F4A7C15 )
counter     = (t × rows × cols + i) × 8 + n
u           = uniform53( mix64( member_seed XOR mix64(counter + 1) ) )
```

- `mix64` is the splitmix64 finaliser. `uniform53(x)` is the top 53 bits of `x` times 2⁻⁵³, a
  double on [0, 1). `t` is 1-based, `i = row × cols + col`, and `n` is the neighbour's position
  in the order N, NE, E, SE, S, SW, W, NW (0 to 7). All arithmetic is modulo 2⁶⁴. The reference
  code is `sim/include/wildfire/model.hpp`.
- The draw does not depend on any earlier draw, so the order in which burning cells are visited
  does not change the result. The CPU and CUDA engines draw identical numbers for identical inputs.
- A test against a neighbour that cannot ignite (`p_ij = 0`) takes no draw. It could never succeed.
- A cell with several burning neighbours is tested once per burning neighbour in a step, each test
  with its own draw. It ignites if any test succeeds.
- The test suite checks the construction: fixed values, uniformity (chi-square over 10⁶ draws),
  and no correlation between adjacent counters, adjacent steps or adjacent members.
- The CPU engine is bit-reproducible for a given seed and inputs on the same compiler and platform.
- Engine 0.1.0 used one sequential stream per member. Results from 0.1.0 and from 0.2.0 or later
  differ for the same seed. Statistically the model is unchanged.

## Output

For each cell, `burn_probability = (number of members in which the cell ever burned) / N`.
A cell that was an ignition point counts as burned in every member.

The engine also writes `arrival_time_mean.tif` (ADR-0021), with float32 mean ignition steps
over only the members in which the cell burned. Initial ignition has step 0; a target marked
in step t ignites at the end of that step and contributes t even if the run stops at that
cutoff. Multiple successful parents contribute once per cell and member. Never-burned cells
have value -1 (also GDAL_NODATA metadata), never a physical arrival time. The grid and
georeferencing match the landscape. Steps have no calibrated duration; see "Step rule" for the
approximate scale.

**Burn probability by a horizon (ADR-0029).** A schema 2 request may give `horizons_min`. For
each horizon of *m* minutes, the engine finds the last step `H` with `H × time_step_s ≤ m × 60`
and writes `burn_probability_<m>min.tif`: per cell, the fraction of members in which the cell
ignited at a step `t ≤ H`. The ignition cell has `t = 0` and counts in every horizon. A horizon
equal to the run's length gives exactly `burn_probability.tif` (`Horizon.RunLengthEqualsBurnProbability`).
The mean arrival time cannot give this: two members arriving at hours 2 and 4 have the same mean as
two arriving at hour 3, but half as much probability of arriving within 3 hours.

Both engines accumulate uint64 ignition-step sums next to burn counts. Conversion uses
`float32(double(sum) / double(count))`, or -1 when count is zero. Probability bytes and the
counter-based random draws are preserved. CUDA records a step only on its successful
first-ignition atomic claim and includes its per-member step array in batch sizing.

## Equivalence tolerance (CPU versus CUDA)

Both engines must produce the same `burn_probability` raster within
`|p_cpu − p_gpu| ≤ 0.01` for every cell, given the same seed and inputs. Floating-point
differences in `exp` and `atan` can change a probability that is extremely close to a
random draw, which makes exact equality unrealistic across devices. Any cell outside the
tolerance fails the GPU test and must be investigated.

Arrival means must differ by at most 1e-3 steps where burn counts agree. Equal counts do
not guarantee equal trajectories or sums. Cells with different counts are excluded from
arrival comparison and reported; tests also report compared-cell counts, require coverage
beyond ignition in spreading scenarios, and check never-burned cells separately. An arrival
mismatch fails the test. Hardware arrival equivalence has not yet been measured.

## Validation (planned, not in MVP)

Validation compares the model with a documented historical fire. The chosen case is the
Kresna Gorge fire of 24–30 August 2017 (2,111 ha at dNBR 0.1 per Gikov and Dimitrov, 2019, whose
2,199.1 ha total also includes a smaller fire of July 2017). The
comparison metric is planned as burned-area overlap (Jaccard index) between a
probability threshold and the observed burned area. Data sources and their status are in
`docs/data/sources.md`. Until validation is complete, every output is labelled as
unvalidated.

## Known limitations

- Fuel moisture is one constant, not per cell or per time.
- In schema 1 a step is not a calibrated unit of time (see "Step rule"). `time_step_s` (12 s, ADR-0023)
  is a rough display scale from one grass model, not a calibration. In schema 2 the step holds only
  inside the calibrated domain (wind 2 to 12 m/s, cells of 30 m and 60 m); outside it the manifest
  says `outside_calibrated_domain: true`.
- No terrain-driven wind, no spotting, no crown fire. Wind may change over time (a wind series), but
  it is the same in every cell. Fuel moisture has no time series.
- Land cover is mapped to fuel classes by a simple table. The mapping is itself uncertain.
- The 0.4 parameters are fitted to published spread-rate models (`calibration.md`), not to observed
  fires. Changing them changes the results. The config file is the
  single place to change them.
- Model 0.3-provisional has a sharp threshold. With the other parameters fixed, a fire on a uniform grass
  field dies out when `fuel_moisture_fraction` is about 0.2 or less and fills the whole 15 km
  grid when it is about 0.4 or more. Between 0.25 and 0.35 the footprint at 400 steps grows
  from under 1 km² to about 100 km². This is typical of spread models built on random
  neighbour-to-neighbour ignition. Small parameter changes can therefore change results a lot,
  and results must be presented as scenarios, not forecasts.

## Parameter history

| Model version | Change | Reason |
|---------------|--------|--------|
| 0.1-provisional | Initial values. `fuel_moisture_fraction` 0.10. | Placeholders so the engine could run. |
| 0.2-provisional | `fuel_moisture_fraction` 0.10 to 0.30. No other value changed. | The 0.10 value was a mistake: it was meant as a moisture content but acts as a multiplier, so it cut every ignition probability by 90 percent. Grass ignited at about 0.045 per neighbour per step and fires died within a few cells. |
| 0.4-calibrated | Config schema 2: `step_s_per_m` 0.2, `fuel_moisture_fraction` 1.0, and per class a fitted `base_ignition`, `burn_steps`, `wind_coefficient` and `slope_coefficient`. | ADR-0029 A1: fitted to published spread rates per fuel class on 30 m and 60 m grids (`calibration.md`). |
| 0.3-provisional | `time_step_s` 60 to 12. No other value changed; no formula reads it, so no result changes (both rasters of the reference run are byte-identical; `config_sha256` and the model version change in `run_manifest.json`). | ADR-0023: the median step that the grass model of Cheney et al. (1998) implies at wind of 3 to 12 m/s (`plausibility.md`). The old 60 s was four to six times off against it. |

How 0.30 was chosen (8 November 2026, CPU engine, 512 × 512 synthetic landscape, 30 m cells,
400 steps, 100 members, wind 6 m/s toward the east):

- Below 0.25 the fire stays under about 1 km across or dies out. At 0.40 and above it reaches
  the grid edge with probability near 1 almost everywhere, so the map has no gradient.
- At 0.30 the footprint at 400 steps is 37 to 80 km² (probability above 0.05) from eight random
  ignition points in grass, shrub and forest. Almost every burned cell has an intermediate
  probability, so the overlay shows a gradient, and most fires stay inside the grid.
- A check on flat, uniform grass confirmed the wind term: a 6 m/s wind toward the east moves
  the burn-probability centroid about 4 km east, and a 12 m/s wind toward the north moves it
  about 4.7 km north.

This is a choice for a readable demonstration, not a calibration. It does not make the model
more accurate. Calibration against the Kresna 2017 fire (T-011) may replace it.

