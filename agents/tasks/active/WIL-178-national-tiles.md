# WIL-178: Sources and builder for landscapes anywhere in Bulgaria

- **Status:** Ready
- **Owner:** agent:claude
- **Depends on:** none (ADR-0030 is accepted)
- **Linear issue:** WIL-178
- **Related ADRs:** ADR-0030
- **Branch:** `feat/WIL-178-national-tiles`

## Goal

The server can hold the pinned source data for the whole country, and one command builds any grid
tile from it, byte for byte the same each time. The measured build time then lets the maintainer
decide whether every tile is built once.

## Scope

**In scope** (sections 3 and 4 of `docs/plans/2026-12-15-WIL-171-on-demand-landscapes.md`)

- `deploy/landscape-sources.sh`, `scripts/data/enumerate_tiles.py`, `scripts/data/make_bulgaria_mask.py`.
- `scripts/data/make_bulgaria_landscape.py`: `--grid-tile`, and windows over several DEM tiles.
- Pins in `data/manifest.json`, `docs/data/sources.md`, `ATTRIBUTION.md`, `docs/model/benchmarks.md`.

**Out of scope**

- The API routes, the store in PostgreSQL, eviction, the web, and the choice of pre-built areas.

## Acceptance criteria

- [ ] `--tile kresna` gives the same bytes as before.
- [ ] Tests cover ids and snapping in both zones and at the seam, the example `bg-35n-041-608`,
  the mask at 1 km, and two identical rebuilds from a clean checkout.
- [ ] A Kresna-area tile from the new grid is compared with the current one, and the tolerance is
  written down.
- [ ] Build time per tile, tile count and total size are recorded with the hardware.
- [ ] The sources and their hashes are on the home server, with the maintainer's yes first.

## Notes for the agent

- The issue says "tiles on the home server". The ADR stores the sources there and builds tiles on
  demand; the ADR wins.
- The PR touches `scripts/data/`, so the GPU runner must be online at the merge.

## Done when

`agents/shared/definition-of-done.md` holds and Codex has reviewed the PR.
