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
f_moisture = fuel_moisture_fraction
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
