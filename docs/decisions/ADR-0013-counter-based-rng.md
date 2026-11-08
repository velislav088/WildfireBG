# ADR-0013: Counter-based random draws for the spread model

- **Status:** Accepted (maintainer decision, delegated to the CTO, 8 November 2026)
- **Date:** 2026-11-08
- **Deciders:** velislav088
- **Related:** ADR-0008 (CPU reference first), `docs/model/spread-model.md`, task T-005 (issue #23)

## Context

The CPU reference engine gives each ensemble member `k` one sequential splitmix64 stream seeded with
`derive_seed(S, k)`. Which random number a given neighbour test receives depends on how many draws came
before it, so it depends on the order in which burning cells are visited.

The spec requires the CUDA engine to match the CPU `burn_probability` within 0.01 in every cell, given
the same seed. With a sequential stream this can only be met in two ways:

1. Run each member serially on the GPU, in the CPU's draw order. Exact, but one GPU thread per member
   leaves almost all of the GPU idle, so the GPU gains little or nothing over the CPU.
2. Use independent random streams on the two devices. Then the two ensembles are different samples.
   With 500 members the sampling error of a probability near 0.5 is about 0.022, so a 0.01 tolerance
   fails on noise alone, whatever the code does.

## Decision

Replace the sequential stream with a **stateless, counter-based draw**. The uniform number for one
neighbour test depends only on the member seed and the identity of the test, not on any earlier draw:

```
u = uniform( mix64( derive_seed(S, k) XOR mix64( counter + 1 ) ) )
counter = (step * cell_count + source_cell_index) * 8 + neighbour_index
```

- `mix64`, `derive_seed` and the 53-bit uniform conversion stay as already defined in
  `sim/include/wildfire/model.hpp`.
- `neighbour_index` follows the spec order N, NE, E, SE, S, SW, W, NW (0 to 7).
- A neighbour test happens once per (step, burning source cell, neighbour). Every test has its own
  counter, so the draw does not depend on visit order, and a cell with several burning neighbours is
  tested once per neighbour, as now.
- The formula above is the proposed construction. The implementer may change it if a statistical check
  shows a problem (uniformity and no correlation between adjacent counters). Any change is recorded in the
  spec. What must hold is that the draw is a pure function of (S, k, step, source cell, neighbour).

## Consequences

- The CPU and CUDA engines draw identical random numbers for identical inputs. Differences can then come only
  from floating-point rounding in `exp` and `tan` flipping a draw that lands within one rounding error of
  the probability. That is rare, and the 0.01 tolerance covers it.
- The GPU can test all burning cells of all members in parallel. This is what makes a real speed-up possible.
- Results are deterministic whatever the thread scheduling. Ignition within a step is a union of independent
  tests, so the order of writes does not matter.
- The CPU output changes. Every CPU result produced before this change differs from one produced after it, even
  with the same seed. The engine version must be bumped, the determinism tests re-baselined, and
  `docs/model/spread-model.md` ("Randomness and reproducibility") rewritten. Statistically the model is unchanged.
- The CPU engine no longer needs to draw for cells in a fixed visit order. It keeps its current loop, and the
  draw for a given test is the same whatever the loop order.
- Unused draws for non-burnable neighbours disappear from the spec: a test against a cell that cannot ignite
  has no effect, and its draw is simply never consumed.
