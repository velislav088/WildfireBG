# ADR-0024: The arrival-time raster in the API

- **Status:** Accepted on 16 November 2026. The maintainer approved this contract change in the
  planning session of that day (comment on the pull request of T-052).
- **Date:** 2026-11-13
- **Deciders:** velislav088 (approved the contract change). Prepared by Claude Code.
- **Related:** ADR-0021 (the engine writes `arrival_time_mean.tif`), ADR-0019 (outputs in PostgreSQL),
  ADR-0015 (the optional `device` field, the pattern followed here), M-16, T-052 (WIL-90), T-053 (WIL-92)

## Context

ADR-0021 added an arrival-time raster to the engine's output: for each cell, the mean step at which it
ignited. The animation (T-053) needs it in the browser. ADR-0021 covers the engine only; the API
contract (`docs/api.md`) has no route for it. ADR-0019 says the worker stores a fixed allowlist of
files in PostgreSQL and the API serves them by run id and fixed name.

## Decision

The API gains one **additive, optional** route and one **optional** result field. No existing route,
field or error code changes, and no migration is needed (`run_outputs` stores files by name).

1. **`GET /v1/runs/{id}/arrival_time.tif`** returns the stored `arrival_time_mean.tif` with media type
   `image/tiff`. It answers `409 run_not_ready` when the run has not succeeded, and `404 run_not_found`
   when the run has no such file.
2. **`GET /v1/runs/{id}/result`** gains an optional `arrival_time_url`, present only when the file
   exists. It is absent, not null, as `device` is (ADR-0015).
3. **The worker stores the file when the engine wrote it.** `arrival_time_mean.tif` is a second,
   optional name beside the required ones. A run from an engine that did not write it still succeeds.
   The size cap of `WILDFIRE_MAX_OUTPUT_BYTES` applies to it like to the others.
4. **`docs/api.md` repeats the units and the no-data value** of `docs/engine-interface.md` (steps,
   ignition cell `0`, no data `-1.0`), so a client needs one document. It says that the unit is
   steps, not a duration, and that any time shown is approximate and next to the step, as
   ADR-0023 sets out.

## Consequences

- A client that does not know the field or the route is unaffected. The API version stays `v1`.
- Old runs, and runs from an older engine, have no arrival file: the field is absent and the route
  answers `404`. The web app must handle that (T-053 shows no time control then).
- Storage grows by about 1 MiB per succeeded run, as for the other raster (ADR-0019). Retention removes
  it with the rest.
- The contract test reads `docs/api.md`: the route is documented above the "Error codes" heading.

## Alternatives considered

- **Always present, with a `null` when missing.** Breaks the pattern of `device` and forces every client
  to handle `null`.
- **A query parameter on the existing file route.** The existing routes name one file each; a new name is
  clearer and cacheable.
- **A new migration or table.** Not needed: the file is one more row of `run_outputs`.
- **Serving a decoded JSON array.** About 262,000 numbers per run in JSON; the browser already decodes
  GeoTIFF for the probability raster.
