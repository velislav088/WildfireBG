# T-068: Bulgaria-wide coverage: decision record, data pipeline and tiles

- **Status:** ADR proposal; implementation not started
- **Owner:** agent:codex, data lane takeover; reviewer: Claude Code
- **Sprint:** 2
- **Depends on:** none formally; final places pass integrates T-066
- **Linear issue:** WIL-108
- **Related ADRs:** proposed ADR-0027
- **Branch:** `feat/T-068-national-tiles`

## Goal

A click anywhere in Bulgaria can be simulated, beyond the existing Kresna tile,
as far as the sprint gate permits.

## Scope

- ADR first: overlapping 512×512, 30 m tiles, 256-cell stride; weigh one national
  raster cut per run. Normal landscapes preserve engine/API/checksum rules.
- Extend the existing landscape builder with same sources/fuel mapping, each
  tile's UTM zone, resumable checksum checks and one national manifest.
- Skip outside-border/almost-entirely-non-burnable tiles; retain audited coverage.
- Kresna id, values, validation, benchmarks and demo stay unchanged.
- Outputs outside git; record tile count, disk size and build time.

## Acceptance criteria

- [ ] ADR accepted by manager under the delegated authority, recorded in ADR.
- [ ] Full set builds from nothing with one command on home server; second is no-op.
- [ ] Every tile passes engine validation; mountain/plain/coast spot tiles match
  CPU/CUDA within the existing equivalence tolerances.
- [ ] Sources and attribution cover wider use.
- [ ] 23 November gate recorded: full build or five named fire-prone regions;
  proposed fallback goes to manager/maintainer without unilateral cancellation.

## How to test

Pipeline fixtures for geometry, source pinning, multi-source inputs, interrupted
build and no-op resume. Preserve Kresna regression. Actual full build on home
server and real CUDA equivalence are separate evidence. Set PG_BIN and run API
Ruff/format/pytest before every push. Shared gpu lock for measured CUDA work;
runner online before data merge and GPU CI verified afterward.

## Notes for the agent

T-069 distributes/lists tiles; T-070 consumes them. Integrate T-066 places per tile.
No home-server mutation without homelab lock and no publishing host ports.

## Done when

All criteria and definition of done hold. A proposal is not a completed pipeline.
