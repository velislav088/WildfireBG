# ADR-0021: Arrival-time output of the engine

- **Status:** Accepted (maintainer approved in the 10 November 2026 session). The "Unit" clause
  is amended by ADR-0023.
- **Date:** 2026-11-10
- **Deciders:** velislav088 (scope approved in M-16 on 10 November 2026; contract approved in the 10 November 2026 session)
- **Related:** `docs/engine-interface.md`, ADR-0008, ADR-0013, M-16 (WIL-72), T-051 (WIL-89), T-052, T-053

## Context

`burn_probability.tif` says whether a cell burns, not when. The animation approved in M-16 needs
the time. It must not change the existing output or the random draws.

## Decision

Contract v1 gains one **additive output** in `--out`:

| File | Content |
|------|---------|
| `arrival_time_mean.tif` | float32 raster, same grid as the landscape. For each cell, the mean step at which it ignited, taken over the ensemble members in which it burned. |

- **Unit:** simulation steps. A step has no calibrated duration (`docs/model/spread-model.md`),
  so the file is never described in minutes or hours.
- **Step number:** a cell marked in step `t` ignites at the end of step `t`, and its arrival is `t`.
  The ignition cell is `0`.
- **No data:** a cell that burned in no member holds `-1.0`. Every other value is `>= 0`.
- **Always written.** There is no request field and no flag. A consumer that does not know the file
  ignores it; requests are unchanged. `schema_version` stays `1`.
- **Manifest:** `run_manifest.json` gains an optional `outputs` list of the file names written
  (`["burn_probability.tif", "arrival_time_mean.tif"]`). Manifests may carry unknown fields
  (compatibility rules), so older readers are unaffected.
- **Method:** per cell, the engine keeps the sum of ignition steps as a 64-bit integer next to the
  existing burn count. The mean is `sum / count` computed once at the end, in double precision and
  then converted to float32.
- **`burn_probability.tif` and the random draws are unchanged.** For the same request the file is
  byte-identical to the one the engine wrote before this change, on CPU and on CUDA.
- **Determinism:** the same engine version, config, landscape, request and seed give a
  byte-identical arrival raster on the same device.
- **CPU and CUDA tolerance:** in the existing equivalence scenarios, where the CPU and CUDA burn counts of a cell
  agree, the arrival means must differ by at most `1e-3` steps. This is a test requirement,
  not a consequence of equal counts: equal counts can still have different ignition-step sums.
  Integer accumulation removes reduction-order rounding, but does not guarantee identical trajectories.
  Cells whose
  counts differ (allowed by the existing `burn_probability` tolerance of 0.01) are excluded from the
  arrival comparison and reported as a count in the test output.
  Tests report compared-cell counts too, require coverage beyond the ignition cell in spreading
  scenarios, and check never-burned cells separately. An arrival mismatch fails the test; it is
  not silently excluded or used to loosen the tolerance.

## Consequences

- The run output grows by one raster of about 1 MiB for a 512 x 512 grid. ADR-0019 stores outputs in
  PostgreSQL; T-052 adds the new name to its allowlist.
- Cost: one integer add per newly ignited cell and one extra array. T-051 records the measured CPU
  and CUDA times next to the old ones.
- The API contract (`docs/api.md`) is not changed by this ADR. T-052 proposes the route and the
  result field in its own pull request.

## Alternatives considered

- **Requested by a request field** (for example `"outputs": ["arrival"]`). Needs a request change and
  an API field for no gain: the cost is small.
- **Median or earliest arrival instead of the mean.** Medians need per-member storage. The earliest
  arrival is the minimum of a noisy sample and looks like a forecast of one fire. The mean over the
  burning members is cheap and honest.
- **Per-member time series.** Too large to store or to send to a browser.
