# ADR-0014: Landscape origin in the landscapes listing

- **Status:** Accepted (maintainer decision, 9 November 2026)
- **Date:** 2026-11-09
- **Deciders:** velislav088
- **Related:** `docs/api.md`, M-05 (WIL-25), T-018 (WIL-34), T-013 (WIL-38), T-007

## Context

T-013 adds the Kresna tile next to synthetic-01, and the web app recentres the map on the
tile the user picks. `GET /v1/landscapes` returned no position, so the app could not know
where a tile is before a run. The run result already returns `grid.origin`, and T-007 places
the overlay assuming that origin is the north-west corner. The contract did not state the
corner (M-05).

## Decision

- `origin` is the north-west corner of the top-left cell, in degrees (WGS 84). Rows run south
  and columns run east.
- Each item of `GET /v1/landscapes` gains `origin` {lat, lon}, the same point as
  `grid.origin` in the run result.
- `bounds` (M-05's second proposal) is not part of this decision. The maintainer decided the
  prototype does not need it. It stays with T-018 (WIL-34).

The change is additive and compatible with contract v1.

## Consequences

- The web app computes the view of a tile from `origin`, `rows`, `cols` and `cell_size_m`
  with the same approximation the overlay uses (`web/src/map/bounds.ts`).
- The overlay and the recentred view use the same corner, so they agree.
- When T-018 adds `bounds`, the app can switch to the exact extent.

## Alternatives considered

- A table of view centres in the web app. Rejected: it duplicates landscape data and must be
  edited for every new tile.
- Recentre only after the first run result. Rejected: the user would have to find the tile by
  hand before the first click.
