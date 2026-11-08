# Spread model specification (v0.1, provisional)

Status: **provisional and uncalibrated.** The parameters are in
`config/spread_model.yaml`. This document specifies the model exactly so the CPU and CUDA
engines implement the same thing and so judges can read it.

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

## Ignition probability

```
p_ij = clamp( base[fuel(j)] × f_moisture × W(θ_ij) × S(s_ij), 0, max_ignition_probability )

W(θ)   = exp( wind_coefficient × V × cos(θ) )
S(s)   = exp( slope_coefficient × tan(s) )
θ_ij   = angle between wind "toward" direction φ and the vector from i to j
s_ij   = atan( (elevation[j] − elevation[i]) / distance_ij )   (radians)
distance_ij = cell_size_m for orthogonal neighbours, cell_size_m × √2 for diagonal
f_moisture = fuel_moisture_fraction   (a dimensionless multiplier, not a moisture content)
```

Notes:

- `fuel(j)` is the **target** cell's class. A non-burnable target has `base = 0`, so it never
  ignites.
- `cos(θ)` is computed with the unit vector from `i` to `j` and the unit vector toward `φ`.
  Calm air (`V = 0`) makes `W = 1`.
- `tan(s)` is bounded: slopes steeper than 60° are treated as 60° to avoid division blow-up.

## Randomness and reproducibility

- Each ensemble member `k` (0 to `N−1`) has its own RNG stream, seeded with
  `derive_seed(S, k)` (a documented 64-bit mix function, specified in `sim/include/…`).
- Each member draws random numbers in a fixed order: step by step, cells in row-major
  order, neighbours in a fixed order (N, NE, E, SE, S, SW, W, NW). The order is part of the
  specification.
- The CPU engine is bit-reproducible for a given seed and inputs.

## Output

For each cell, `burn_probability = (number of members in which the cell ever burned) / N`.
A cell that was an ignition point counts as burned in every member.

## Equivalence tolerance (CPU versus CUDA)

Both engines must produce the same `burn_probability` raster within
`|p_cpu − p_gpu| ≤ 0.01` for every cell, given the same seed and inputs. Floating-point
differences in `exp` and `atan` can change a probability that is extremely close to a
random draw, which makes exact equality unrealistic across devices. Any cell outside the
tolerance fails the GPU test and must be investigated.

## Validation (planned, not in MVP)

Validation compares the model with a documented historical fire. The chosen case is the
Kresna Gorge fire of August 2017 (about 2,199 ha, per Gikov and Dimitrov, 2019). The
comparison metric is planned as burned-area overlap (Jaccard index) between a
probability threshold and the observed burned area. Data sources and their status are in
`docs/data/sources.md`. Until validation is complete, every output is labelled as
unvalidated.

## Known limitations

- Fuel moisture is one constant, not per cell or per time.
- No terrain-driven wind, no spotting, no crown fire, no weather time series.
- Land cover is mapped to fuel classes by a simple table. The mapping is itself uncertain.
- Parameters are not calibrated. Changing them changes the results. The config file is the
  single place to change them.
- The model has a sharp threshold. With the other parameters fixed, a fire on a uniform grass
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

