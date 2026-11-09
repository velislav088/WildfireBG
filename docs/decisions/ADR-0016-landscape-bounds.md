# ADR-0016: Read-only landscape bounds

- **Status:** Accepted
- **Date:** 2026-11-09
- **Deciders:** velislav088 (decision delegated in Linear to the implementer)
- **Related:** ADR-0014, `docs/api.md`, M-05 / WIL-25, T-018 / WIL-34

## Context

The map needs the actual tile extent before submission. Approximating degrees from
cell size duplicates projection logic and can disagree with the Kresna manifest.
The maintainer delegated this decision in the current session; the delegation and
chosen field are recorded in Linear on M-05 and T-018.

## Decision

Keep ADR-0014's north-west outer corner of the top-left cell as origin. Add
read-only `bounds: {south, west, north, east}` in WGS 84 degrees to landscape
listing items and to `grid` in run results. No request accepts these fields.

Use the Kresna manifest's `bounds.lonlat` values, reordering its west/south/east/north
array into named fields. For older synthetic manifests with no bounds, transform
all four outer raster corners and take their latitude/longitude envelope. Reject
malformed metadata as the existing `service_unavailable` error. Bounds describe
the display envelope; raster-based ignition validation remains authoritative.

## Alternatives and consequences

Deriving every extent again from raster dimensions would ignore the manifest's
published rounding; hard-coding the Kresna rectangle in the web app would duplicate
tile metadata. Using manifest values preserves one source of truth. Synthetic
fallback keeps existing locally generated landscapes usable. This additive v1
change preserves error codes and the accepted origin, and lets the map stop
estimating distances in degrees. Existing ADRs are unchanged.
