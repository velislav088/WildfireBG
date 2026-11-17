# ADR-0026: Pinned settlements beside each landscape

- **Status:** Proposed; awaiting manager acceptance
- **Date:** 2026-11-17
- **Deciders:** Pending. The manager may accept under the maintainer's delegation of 16 November 2026; the author cannot self-accept.
- **Related:** T-066, T-034, T-068, ADR-0014

## Context

The map needs settlement points to explain which places lie in a simulated fire's
path. Browser queries to a live third-party service would make the answer change
between runs and reveal the user's selected area. Extract once, pin the result,
and serve it with the landscape. This is a data-lane takeover: Codex implements
the pipeline and API; Claude Code reviews it and owns the consuming interface.

## Decision

### Data and provenance

1. Add `scripts/data/extract_places.py`. It takes a landscape directory, an
   explicit source snapshot/retrieval date and either a cached Overpass JSON
   extract or an explicitly requested fetch. Query OSM settlement nodes tagged
   `place=city`, `town` or `village` inside the landscape's WGS84 envelope. These
   are representative settlement points, not administrative boundaries or an
   authoritative population register. Hamlet/suburb/locality tags and polygon
   centroids are outside this first version. State that coverage limitation.
2. Clip points to the actual raster extent by projecting into its CRS as well
   as checking the WGS84 envelope. This prevents the envelope's extra corner
   area from producing points outside a rotated/projected tile. The same CLI
   accepts any landscape directory, including future Bulgaria tiles.
3. Write canonical UTF-8 `places.geojson`, sorted by numeric OSM node id, with
   finite WGS84 `[longitude, latitude]` Point coordinates. Preserve only the
   fields in the exact contract below, never arbitrary OSM tags or contacts.
   `name_bg` uses `name:bg`, or the ordinary `name` when it contains Cyrillic;
   missing Bulgarian names are null. `name_latn` uses a Latin-script `name:en`,
   `name:latin`, `int_name` or ordinary Latin-script `name`, then a documented deterministic transliteration
   of the Bulgarian name. Skip completely unnamed nodes and report their count.
   Population is a non-negative integer only when the tag is unambiguous;
   otherwise null. It is not an estimate derived from the simulation.
4. Add optional `places` metadata to the landscape manifest: fixed `file`
   value `places.geojson`, the output's SHA-256, `source` (`OpenStreetMap` or
   `synthetic`), `source_date` (ISO date or null for synthetic), `source_sha256`
   (cached extract SHA-256, or null), extraction bounds, generator version and
   `licence` (`ODbL-1.0` or null for synthetic). The existing raster checksum
   values, engine manifest schema and model are unchanged. The API validates
   the fixed file name, content and SHA-256 before serving it.
5. Keep raw OSM responses out of git. Cache them in ignored data storage and
   record their exact checksum; reusing the cache reproduces the same output
   bytes. A fresh download is not claimed to reproduce a historical snapshot
   byte-for-byte. Document the cached-extract rebuild command and the separate
   explicit refresh/pinning command. Changed source bytes fail the expected
   checksum check rather than silently updating pins. The small derived sidecar
   and manifest pin may be committed under ODbL so a checkout can serve the data.
6. Synthetic landscapes return an empty collection, with no claim that real
   settlements belong to artificial terrain. An explicit synthetic marker or
   known synthetic fixture identifies that case; do not infer it from missing
   data or return empty for an unavailable real extract.

### Attribution before use

Before fetching or using the extract, add the source/licence row in
`docs/data/sources.md` and the matching notice in `docs/data/ATTRIBUTION.md`.
The derived settlement database remains ODbL-1.0 and separate from GPL code and
the raster datasets. Include the OSM credit and licence link in the GeoJSON.
The consuming map footer must display the linked credit when settlements are
shown; coordinate that with T-034's owner rather than editing its UI here.

Sources checked on 17 November 2026:

- [OSM copyright and licence](https://www.openstreetmap.org/copyright).
- [OSMF attribution guidelines](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines).
- [OSM village tagging](https://wiki.openstreetmap.org/wiki/Tag:place=village).

### Exact API contract addition

After acceptance, insert this section immediately before `POST /v1/runs`,
verbatim. It does not replace the cluster endpoint additions of ADR-0025.

<!-- BEGIN PLACES CONTRACT -->
### `GET /v1/landscapes/{id}/places`

Returns `200` with a GeoJSON `FeatureCollection` of settlement points inside the
landscape. The media type is `application/geo+json`. The collection has `type`,
`features`, `attribution` (a string), `licence` (`ODbL-1.0` or null for synthetic),
`attribution_url` (the OSM copyright link, or null for synthetic), and `source_date`
(an ISO date, or null for synthetic). Synthetic landscapes return an empty
`features` array. Missing data for a real landscape is an error, not an empty list.

Each feature has `type: Feature`, a stable `id` of the form `node/<decimal id>`,
`geometry` with `type: Point` and finite WGS84 `[longitude, latitude]` coordinates,
and `properties` containing only `name_bg` (a string or null), `name_latn` (a string
or null), `kind` (`city`, `town` or `village`), and `population` (a non-negative
integer or null). At least one name is present. Latin names may be a deterministic
transliteration when OSM has no Latin-script name. Population and settlement
coverage may be incomplete. Features are ordered by numeric OSM node id.

Only the landscape's fixed, checksum-verified `places.geojson` is served; the id
never selects an arbitrary filesystem path. Successful responses have
`Cache-Control: public, max-age=3600` and a quoted SHA-256 `ETag` of the served
bytes. A matching `If-None-Match` returns `304` with no body and the same cache
headers. Unknown or unbuilt landscape returns `404` with `landscape_not_found`.
A missing, unreadable, malformed or checksum-mismatched real sidecar returns
`503` with `service_unavailable`, without private path or source diagnostics.
<!-- END PLACES CONTRACT -->

No existing route, error code, engine interface or model schema changes.

## Alternatives considered

- Live browser Overpass queries: no reproducible artifact and an external runtime
  dependency; rejected.
- A separate geographic database: unnecessary for small per-tile point files.
- OSM administrative polygons/centroids: a larger deduplication and geometry
  problem. This version deliberately uses settlement nodes and states the limit.

## Consequences and verification

- This dataset describes places, not predicted damage, evacuations or operational
  arrival times. The existing simulation limitations still apply.
- A point can belong to overlapping tiles. It retains the same OSM id; consumers
  can deduplicate across tiles without changing this endpoint.
- Source refresh is explicit and changes pins, date and ETag together. A raster
  rebuild that overwrites its manifest must preserve or regenerate places metadata;
  the T-068 pipeline must integrate this hook.
- Test cached-input reproducibility, Bulgarian and Latin names, missing population,
  source/output checksum refusal, ordering, out-of-grid points, synthetic empty
  output and unknown/unsafe ids. API tests cover media type, cache/ETag/304,
  malformed/missing data and privacy. Add the mocked route and run Playwright.
- Real Kresna acceptance needs an actual pinned extract with Bulgarian names,
  not only invented fixtures. The proposal alone completes no implementation
  criterion and does not authorize editing `docs/api.md` before acceptance.
