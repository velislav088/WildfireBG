# ADR-0027: Resumable national landscape tiles

- **Status:** Proposed; awaiting manager acceptance
- **Date:** 2026-11-17
- **Deciders:** Pending. The manager may accept under the maintainer's delegation of 16 November 2026; the author cannot self-accept.
- **Related:** T-068, T-066, T-069, T-070, ADR-0012, ADR-0014, ADR-0019

## Context

Kresna is a single 512-cell landscape. Country-wide on-demand raster cuts would
require new request, scheduling and checksum rules. Fixed overlapping landscapes
can use the current engine, API and worker contract unchanged. The existing
builder supports only a single DEM source tile per landscape, so national builds
also need multi-source windows and resumable output checks.

## Decision

1. Build a deterministic grid of **512 × 512 cells at 30 m**, with **256-cell
   (7,680 m) stride**, in UTM zones 34N and 35N. Centres and grid edges align to
   30 m coordinates. A tile uses the UTM zone of its centre. Generate candidates
   over the country's boundary plus enough exterior centres to cover border
   points; include overlap at the zone seam. Stable ids encode zone and integer
   grid indices, independent of traversal order. Preserve `kresna` separately,
   byte-for-byte, with its existing id, manifest, pins, validation and benchmarks.
2. A full regular grid puts a point at most half a stride from the nearest
   centre on either axis: approximately **3,840 m** of margin to each tile edge.
   Clipping the candidate set and filtering non-burnable tiles can break that
   property. Audit actual retained coverage and seam/border cases; do not claim
   the margin from the stride alone. Record minimum measured margins and any
   uncovered burnable area. A failed coverage audit prevents a full-country
   success claim and must be fixed or reported under the gate below.
3. Use the same Copernicus DEM GLO-30, CGLS Land Cover 100 m epoch 2019 source and
   unchanged fuel mapping as Kresna. Mosaic every DEM source intersecting an
   output window before bilinear resampling; use nearest-neighbour land-cover
   resampling. Keep the deterministic engine GeoTIFF subset. Validate source
   nodata and mapping failures explicitly; never fill a failed download with
   fabricated terrain or silently change a checksum.
4. Use a pinned **geoBoundaries gbOpen BGR ADM0** boundary to classify candidate
   intersections, not as an engine input. The current metadata names boundary
   id `BGR-ADM0-55223397`, represented year 2019, with a commit-specific download.
   Pin the exact retrieved metadata and geometry SHA-256 before use; record
   licence/credit in sources and attribution first. The API describes gbOpen as
   CC-BY-4.0-compliant, while this layer lists original source Public Domain;
   retain both provenance statements and the geoBoundaries credit. This is a
   coarse cartographic coverage boundary, not a cadastral assertion.
5. Skip candidates with no country intersection. After fuel mapping, a candidate
   with less than one percent burnable cells is eligible for skipping only if
   removing it leaves no otherwise-covered burnable country point uncovered.
   Keep necessary boundary/seam or isolated-patch tiles. Record each skip and
   its reason in the national build manifest; the source mask is an assumption,
   not verified fire susceptibility.
6. Extend `make_bulgaria_landscape.py` behind a separate national mode, preserving
   the existing `--tile kresna` command and its bytes. Source downloads are cached
   and checksum-verified. A normal build consumes pinned sources only; source
   acquisition/pin refresh is explicit and recorded. Produce each landscape in
   a sibling temporary directory, validate it and atomically install it. Never
   resume from a half-written directory or overwrite a verified tile on a
   no-op run. Resume checks verify the recipe, source pins, output checksums and
   optional places metadata; any change requires an explicit rebuild.
7. Write an atomically replaced **national manifest** outside git, containing the
   recipe version, cell size, stride, projection rules, boundary/source pins,
   stable ordered tile ids and paths, each manifest/output checksum, build and
   skip status/reasons, total tile count, bytes, elapsed build time and coverage
   audit. Generated rasters, extracts, national manifests and scratch files stay
   out of git. Commit the build recipe/source pin metadata and a small measured
   evidence report, with no private host paths or addresses.
8. Run T-066's accepted places extractor per generated tile. Its source/date and
   sidecar pin must survive resume; an absent expected sidecar is incomplete,
   not a successful tile. If T-066 is not yet merged, terrain construction may
   proceed as an explicit intermediate stage; final acceptance requires the
   integrated per-tile pass. Keep its ODbL point database separate from rasters.

### Verification and gate

- After acceptance, document one normal pinned build command that starts from
  no outputs and a second identical invocation that verifies and writes nothing.
  A separate explicit acquisition mode creates source pins; never imply that
  changing third-party responses are automatically accepted.
- On the home server, measure actual tile count, disk bytes and build time.
  Every admitted tile must pass the engine's normal input/checksum validation;
  record the engine/config version and source/recipe digests with that evidence.
- Select a mountain, plain and coastal tile. Run identical seeded CPU and CUDA
  requests and compare probability/arrival output using the project's existing
  equivalence tolerances. GPU timing uses the shared gpu lock. Unit fixtures
  and a CPU-only build are not that evidence.
- Test multi-DEM windows, both zones/seam, border intersections, holes in masks,
  filtering, stable ids, source drift, interrupted output, corrupt resume data,
  changed recipe and true no-op rebuilds. Existing Kresna regression stays green.
- **23 November gate:** if the full set is not building by then, record the
  evidence and propose the five-region fallback to the manager/maintainer.
  Proposed regions: Kresna, Rhodopes, Sakar, Strandzha and Stara Planina, each
  with an explicit centre and the same tile format. They are demonstration
  coverage choices, not a risk ranking. Do not cancel issues or change due dates
  autonomously; the maintainer decides the cut under the session's gate rule.

### Contracts and ownership

No engine/API contract, model schema, existing landscape identity or worker
checksum rule changes. The pipeline's national manifest is build metadata;
T-069 distributes/lists its ordinary landscape directories and T-070 selects
the nearest usable tile. Those tasks must not advertise complete coverage or
the 3.8 km margin beyond the audit actually achieved. Codex writes this
`scripts/data/` takeover; Claude Code reviews it. A merge touching it requires
the laptop runner online and verification of the merge-commit GPU job.

## Alternative considered

A single national raster cut per request reduces duplicated terrain storage and
could centre every ignition exactly. It changes run/landscape identity, worker
source validation, the API and file-delivery boundaries, so it is rejected for
this sprint. The extra fixed-tile storage is acceptable only after actual size
and free-space measurements; this ADR does not claim those measurements exist.

## Sources checked on 17 November 2026

- [geoBoundaries API and archival access](https://www.geoboundaries.org/api.html).
- [BGR ADM0 metadata](https://www.geoboundaries.org/api/current/gbOpen/BGR/ADM0/).
- Existing DEM/land-cover provenance and terms in `docs/data/sources.md`.

## Consequences

Overlap costs additional storage and source-processing time. The build is an
offline operation and workers still verify fixed landscape inputs. A grid is
not a promise of scientific validity, complete OSM population coverage or
operational forecasting. The manager must accept this decision before the
pipeline is changed; the full home-server build is currently blocked on tailnet
access and remains an acceptance criterion, not an inferred success.
