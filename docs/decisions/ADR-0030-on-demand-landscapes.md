# ADR-0030: Landscapes on demand anywhere in Bulgaria, with pre-built high-risk areas

- **Status:** Proposed
- **Date:** 2026-12-11
- **Deciders:** The maintainer accepts or rejects.
- **Amends:** ADR-0019, section 5 (landscape-aware claims: a worker may also serve landscapes
  stored in PostgreSQL). **Extends:** ADR-0028 (two new limits), ADR-0014 and ADR-0016 (the
  listing gains fields; origin and bounds keep their meaning). Changes the contract `docs/api.md`
  (two routes and new fields), the landscape manifest (additive fields) and the worker.
- **Related:** Linear WIL-158 (phase B1, due 24 January 2027), ADR-0009, ADR-0017, ADR-0022,
  ADR-0029, `scripts/data/make_bulgaria_landscape.py`, `docs/data/sources.md`, `data/manifest.json`

## Context

The feature approved on WIL-158: *click any point in Bulgaria and simulate there*. Today the live
site has two landscapes, `kresna` and `synthetic-01`. What exists, read from `main` (c4ff85b):

- **One real tile, built by hand.** `scripts/data/make_bulgaria_landscape.py --tile kresna` builds
  a square of 512 × 512 cells of 30 m (15.36 km) in the UTM zone of the tile's centre, from
  Copernicus DEM GLO-30 (source D1) and Copernicus Land Cover 100 m, epoch 2019 (D2). Tiles are a
  fixed table in the script (`TILES`), with only `kresna` in it.
- **Sources are pinned.** Each DEM tile and each land-cover window is checked against a SHA-256 in
  `data/manifest.json`; a mismatch stops the build. D2 is read as a window of the 1.7 GB global
  file over HTTP range requests ([Zenodo record 3939050](https://zenodo.org/records/3939050),
  CC BY 4.0).
- **The script supports one DEM tile only.** It stops with "only single-tile windows are
  supported" when the window crosses a whole degree. Many tiles in Bulgaria cross one.
- **Landscapes are directories on each machine's disk.** The API lists every directory with a
  `manifest.json` and both rasters (`landscapes.py`), and reads `fuel.tif` to turn an ignition
  point into a cell. Each worker lists the landscapes whose raster checksums match their manifest,
  every ten minutes, and claims only runs for those (ADR-0019, section 5). The homelab has three
  separate copies: the Compose volume (API and CPU worker), the native GPU worker's
  `~/.local/state/wildfirebg/landscapes/`, and the laptop worker has its own. A landscape built
  on one machine does not reach the others.
- **Size of one landscape.** `elevation.tif` is float32 (1 MiB for 512 × 512) and `fuel.tif` is
  uint8 (256 KiB). The Kresna directory on the homelab uses 1.3 MB (`du`, 11 December 2026).
- **The engine reads only some manifest fields.** It requires `schema_version` 1, `rows`, `cols`,
  `cell_size_m` and `checksums`, and ignores other fields (`sim/src/landscape.cpp`). It records
  the SHA-256 of the manifest bytes in each `run_manifest.json` as `landscape_sha256`.
- **Run outputs already live in PostgreSQL** (ADR-0019), so remote workers need only a database
  connection.
- **Disk on the homelab** (`df -h ~`, 11 December 2026): 218 GB, 39 GB used, **169 GB free**, one
  file system for the home directory and Docker. Memory: 15 GiB. Six CPU threads.
- **The web relief (T-088)** is baked for Kresna only (`web/public/terrain/kresna/`). It is not
  in scope here.

The model's calibrated domain (ADR-0029) covers 30 m and 60 m cells, 10 m wind of 2 to 12 m/s
and slopes up to 20°; it does not depend on the place.

## Decisions to make

1. The API: how a client asks for an area at a point, learns its state and runs on it.
2. Where the build runs, where the source data lives, how long a build may take.
3. Size, grid and coordinate system; borders and the sea; the calibrated domain.
4. The cache: where the rasters live, the disk budget and eviction.
5. The pre-built high-risk areas.
6. Security and abuse.
7. Rollout and compatibility.

## 1. The API

### Options

**A1. A separate resource for areas (`POST /v1/areas`).** Clear, but a second word for the same
thing: what the client runs on is a landscape. Rejected for the term.

**A2. Runs at a point, with the landscape built implicitly.** `POST /v1/runs` takes a point and no
`landscape_id`; the run waits in a new state until its landscape exists. One request for the
client, but it adds a run state to contract v1, mixes the build's failures into the run's, and the
queue deadline of ADR-0029 would count build time. Rejected.

**A3. Ask for a landscape at a point; run on it by id (recommended).** `POST /v1/landscapes` takes
a point and returns the landscape that serves it, built or being built. The client polls
`GET /v1/landscapes/{id}` until `ready`, then submits `POST /v1/runs` with that `landscape_id`, as
today. Runs do not change.

### Decision (proposed): A3

**Grid ids make requests idempotent.** A point is snapped to a fixed grid (section 3), and the
grid tile's id is the landscape's id. Every click that snaps to the same tile gets the same
landscape. No `Idempotency-Key` is needed: a repeated request finds the same row.

**`POST /v1/landscapes`.** Body, strict as `POST /v1/runs` (an unknown field is `422
invalid_request`):

```json
{ "point": { "lat": 42.1234, "lon": 24.7468 } }
```

`point.lat` and `point.lon` have the ranges of `ignition` today. The API answers in this order:

1. **A fixed or pre-built landscape contains the point:** `200` with that landscape, state
   `ready`. "Contains" means the point's cell is at least 128 cells (3,840 m) from every edge.
   `kresna` and the pre-built areas qualify; `synthetic-01` never does, because it is not real
   terrain. If several qualify, the one whose centre is nearest wins.
2. **On-demand building is off** (`WILDFIRE_ON_DEMAND_LANDSCAPES=false`): `503
   service_unavailable`, message "On-demand landscapes are off", `Retry-After: 3600`.
3. **The point is outside Bulgaria** (section 6): `422 ignition_outside_landscape`, message
   "Point is outside Bulgaria", `details: { "coverage": "bulgaria" }`.
4. **The snapped tile already has a row:**
   - `ready`: `200`. Its `last_used_at` is set to now.
   - `queued` or `building`: `202`.
   - `failed` less than `WILDFIRE_LANDSCAPE_RETRY_AFTER_FAILURE_S` ago (default 3,600): `200` with
     state `failed` and its `error`. Later, it is queued again as a new build (step 5).
   - `evicted`: queued again as a new build (step 5).
5. **A new build** is checked against the limits of section 6, in this order: the client's build
   limit (`429 rate_limited`, `Retry-After: 3600`), the build queue cap (`503
   service_unavailable`, `Retry-After: 60`), a live builder (`503 service_unavailable`, "No worker
   can build this landscape", `Retry-After: 60`), and the store budget (`503
   service_unavailable`, "Landscape store is full", `Retry-After: 3600`). Then the row is queued
   and the answer is `202`.

**`GET /v1/landscapes/{id}`.** Returns one landscape in the shape below, for any id: fixed,
synthetic, pre-built or on demand. An unknown id, or a grid id that was never requested, is `404
landscape_not_found`. A `GET` never starts a build.

**The landscape object.** The listing's item gains fields; the shape is the same in the listing,
in `GET /v1/landscapes/{id}` and in the answer to `POST /v1/landscapes`:

```json
{
  "id": "bg-35n-041-608",
  "kind": "on_demand",
  "state": "queued",
  "name": "42.155 N, 24.759 E",
  "rows": 512,
  "cols": 512,
  "cell_size_m": 30,
  "origin": { "lat": 42.22248, "lon": 24.66390 },
  "bounds": { "south": 42.08425, "west": 24.66390, "north": 42.22611, "east": 24.85456 },
  "queue_position": 1,
  "links": { "self": "/v1/landscapes/bg-35n-041-608" }
}
```

The example is the tile of the point in the request above, computed with pyproj: easting
313,751 m and northing 4,665,934 m in zone 35N give `i` 41 and `j` 608 (section 3).

- `kind`: `synthetic`, `fixed` (`kresna`), `prebuilt` or `on_demand`.
- `state`: `queued`, `building`, `ready`, `failed` or `evicted`. Fixed and synthetic landscapes
  are always `ready` when they are listed.
- `rows`, `cols`, `cell_size_m`, `origin` and `bounds` are known from the id before the build, so
  the map can outline the square at once. Their meaning is that of ADR-0014 and ADR-0016.
- `name`: for an on-demand landscape, its centre as `"<lat> N, <lon> E"` with three decimals.
  Pre-built areas carry the name from their reviewed list (section 5). The web app may show its
  own text instead.
- `queue_position`: one-based while `queued`, as for runs; omitted in other states.
- `error`: `{code, message, details}` while `failed`, else omitted.
- `steep_burnable_share`: when `ready`, the share of burnable cells steeper than 20° (section 3).
  Omitted for a fixed or synthetic landscape until its manifest carries the value.
- `time_step_s`: as ADR-0029, item 10, for every landscape.

**`GET /v1/landscapes`** keeps its shape. Its items gain `kind`, `state` (always `ready`),
`steep_burnable_share` and `links`. It lists fixed, synthetic and pre-built landscapes only.
On-demand landscapes are not listed: there may be over a thousand, and a client reaches them by point or id.

**Runs.** `POST /v1/runs` is unchanged. Its `landscape_id` may name a stored landscape.
- A stored landscape that is not `ready` is `404 landscape_not_found`, with message "Landscape is
  not ready" and `details: { "state": "<state>" }`. Old clients already handle that code.
- The check of a live worker (ADR-0029) counts only workers that serve stored landscapes
  (section 4).
- `GET /v1/runs/{id}/result` reads `grid` from the landscape's row, which is kept after eviction
  (section 4). So a result stays readable while its outputs are retained, even when the landscape
  was evicted. Today's text "`404 landscape_not_found` if the run's landscape is no longer
  available" stays true for fixed landscapes removed from disk.

**Polling.** The web app polls `GET /v1/landscapes/{id}` every 2 seconds while `queued` or
`building`. That is 30 requests a minute, far inside the request limit of ADR-0028.

**Error codes.** No new code. The table of the stable codes in `docs/api.md` does not change.

## 2. Where the build runs and where the data comes from

### Options for the builder

**B1. The API builds in its request.** No queue, but a request would hold a CPU for seconds, the
API container is read-only, and a crash would take the API with it. Rejected.

**B2. Any worker builds.** Every worker would need the 1.1 GB of sources (below), including the
laptop. Rejected.

**B3. A dedicated builder process on the homelab, fed from PostgreSQL (recommended).** A new
Compose service, `landscape-builder`, from the same image as `worker-cpu`, running
`python -m wildfirebg_api.worker --landscape-builds`. It claims only builds, never runs, so a build
never delays a run and a long run never delays a build. The homelab is the machine that is always
on (ADR-0022).

### Options for the source data

**R1. Download per build from the original URLs.** Today's script does this for Kresna. It
puts the network and Zenodo in every click's path, and its D2 window would have to be pinned per
tile after the fact. Rejected.

**R2. A pinned national source set, prepared once (recommended).**
- **Elevation:** the 28 Copernicus DEM GLO-30 tiles from N41 to N44 and from E022 to E028. All 28
  exist in the AWS bucket `copernicus-dem-30m`; together they are 1,113,928,795 bytes (1.04 GiB),
  measured by `HEAD` requests on 11 December 2026. "Ocean areas do not have tiles, there one can
  assume height values equal to zero" ([AWS registry](https://registry.opendata.aws/copernicus-dem/)).
  Licence: the Copernicus DEM licence, already checked for D1 in `docs/data/sources.md`
  ([licence page](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM)).
- **Land cover:** one window of the D2 global file around Bulgaria, read once over HTTP range
  requests, as for Kresna. At D2's pixel of 1/1008 degree (the geotransform pinned in
  `data/manifest.json`), a window of about 6.6° × 3.3° is about 6,650 × 3,330 pixels, about
  22 MB as uint8 (estimate).
- **Pins:** each DEM tile and the land-cover window get a SHA-256 in `data/manifest.json`, with
  the existing fields (`dataset`, `url`, `retrieved`, `sha256`). The existing Kresna entries stay.
- **Preparation:** a one-off script, `deploy/landscape-sources.sh`, fills a new volume,
  `landscape-sources`, and verifies every pin. It also lists the land-cover classes present in the
  window. If a class is not in `LAND_COVER_TO_FUEL`, it stops: the mapping is changed only with a
  written reason (`docs/data/sources.md`), never guessed at build time.
- **At build time** the builder reads only that volume, mounted read-only. It never opens a URL.

### Decision (proposed): B3 with R2

- **Queue.** Builds are rows in a new table `landscapes` (section 4), claimed with
  `SELECT … FOR UPDATE SKIP LOCKED`, as runs are (ADR-0009). Lease and heartbeat follow ADR-0019:
  `WILDFIRE_LEASE_SECONDS` (45), renewal every third of it, `WILDFIRE_MAX_ATTEMPTS` (3). After the
  last attempt the landscape is `failed` with `service_unavailable`, "Landscape build failed".
- **The build itself** is `make_bulgaria_landscape.py`, run as a subprocess (so a GDAL crash
  cannot take the builder down), in a temporary directory, with:
  - a new argument `--grid-tile <id>` in place of the `TILES` table, and `--sources-dir` for the
    offline volume;
  - DEM windows that cross tile edges: the window is reprojected from every DEM tile it touches
    into one destination grid. Today's single-tile limit is removed;
  - generator version `1.1.0`.
- **Success is one transaction,** as in ADR-0019: insert both rasters into `landscape_files`, set
  the row to `ready` with its manifest and checksums, on condition of the same lease token.
- **How long.** No measurement exists yet. Two reprojections of 512 × 512 cells from local files
  should take seconds. The implementation measures the build on the homelab and records it in
  `docs/model/benchmarks.md`. Limits:
  - `WILDFIRE_LANDSCAPE_BUILD_TIMEOUT_S`, default 120: the subprocess is killed and the attempt
    fails.
  - `WILDFIRE_LANDSCAPE_QUEUED_DEADLINE_S`, default 600: a build queued longer fails with
    `service_unavailable`, "No worker could build this landscape", applied when the API next looks
    at it, as ADR-0029 does for runs.
  - The web app says "taking longer than usual" after 60 seconds.
- **Who may build.** A worker builds only with `WILDFIRE_BUILD_LANDSCAPES=1` and a
  `WILDFIRE_LANDSCAPE_SOURCES_DIR` whose pins verify at start. It reports `builds_landscapes` in
  `worker_models` each heartbeat; step 5 of section 1 needs one seen in the last 45 seconds.

## 3. Size, grid and coordinate system

### Options for the grid

**G1. Centre the square on the click.** Every click is a new landscape; nothing is shared and the
cache fills fastest. Rejected.

**G2. Snap to non-overlapping tiles of 15.36 km.** About 470 tiles cover the country's
110,993.6 km² ([Wikipedia](https://en.wikipedia.org/wiki/Geography_of_Bulgaria)). But a click
can land on a tile's edge, where the fire leaves the grid at once. Rejected.

**G3. Snap to tile centres every 7,680 m, half a tile (recommended).** Tiles overlap. A click is
always at least 3,840 m (128 cells) from every edge of its tile. About 1,880 centres fall inside
the country (110,993.6 / 7.68²), so caching all of Bulgaria would take about 2.5 GB.

### Options for the coordinate system

**C1. The UTM zone of the point (recommended).** As Kresna today (EPSG:32634). Bulgaria spans
zone 34N (west of 24° E) and zone 35N (24° E and east). Cells are 30 m in metres of the zone.

**C2. One national system:** BGS2005 / CCS2005, EPSG:7801, Lambert conformal conic, area of use
"Bulgaria - onshore" ([epsg.io](https://epsg.io/7801)). One grid for the country, but a second
kind of landscape next to Kresna's UTM, and the area of use excludes the sea.

**C3. ETRS89-LAEA (EPSG:3035).** The EU's equal-area grid; same objection as C2.

C2 and C3 are not rejected on accuracy, only on adding a second system.

### Decision (proposed): G3 in C1

- **Zone:** 34 if the point's longitude is below 24.0, else 35. The CRS is EPSG:32634 or
  EPSG:32635.
- **Snapping:** with the point's easting `E` and northing `N` in that zone, `i = floor(E / 7680 +
  0.5)` and `j = floor(N / 7680 + 0.5)` (half rounds up; not Python's `round`).
- **The tile:** centre `(7680 i, 7680 j)`; west edge `7680 (i − 1)`, north edge `7680 (j + 1)`;
  512 × 512 cells of 30 m. 7,680 is 256 × 30, so the corners fall on the 30 m grid, as
  `utm_window` already requires.
- **Id:** `bg-<zone>n-<i>-<j>`, with `i` and `j` as three digits, for example `bg-35n-041-608`.
  The pattern is `^bg-3[45]n-[0-9]{3}-[0-9]{3}$`. The API rejects any other stored id; it is
  never joined into a path without passing that pattern.
- **Size:** 512 × 512 stays: `WILDFIRE_MAX_GRID_CELLS` is 512, and ADR-0029's timing (A1) is
  measured on that grid.
- **Near a zone edge** a tile reaches up to about 11.5 km into the other zone. UTM stays accurate
  there. The difference between grid north and true north grows to about 2° at the zone edges in
  Bulgaria (`γ ≈ Δλ · sin φ`, with `Δλ` ≤ 3° and `φ` ≤ 44.3°). Kresna has about 1.4°. Whether
  the engine applies `toward_deg` from grid north was not checked for this ADR; the
  implementation checks it and states the result in `docs/model/spread-model.md`.

### Borders and the sea

- **The point must be in Bulgaria** (section 6). **The tile need not be.** A tile near the border
  includes Greek, North Macedonian, Serbian, Romanian or Turkish ground, from the same sources. A
  fire is not stopped at a border, and the model treats that ground like any other.
- **Sea and the Danube:** land cover class 200 (open sea) and 80 (permanent water) map to
  non-burnable, and sea cells have height 0. A click on such a cell gets the existing
  `422 ignition_not_burnable` when the run is submitted.
- **The window's reach:** a tile reaches at most 11.52 km from the click (half a tile plus half
  the snapping step). The preparation script (section 2) checks, from the boundary file of
  section 6, that the 28 DEM tiles and the land-cover window cover Bulgaria plus that margin, and
  stops if they do not.

### The calibrated domain (ADR-0029)

- **Cell size:** 30 m, inside the domain.
- **Slope:** ADR-0029 publishes, per landscape, the share of burnable cells steeper than 20°.
  The builder computes it for every new landscape and stores it in the manifest as
  `calibration.steep_burnable_share`. The API returns it, and the app shows it next to the
  result: mountain tiles (Rila, Pirin, the Rhodopes) will have a much larger share than Kresna.
- **Fuels:** the land-cover-to-fuel table stays an assumption, the same for every tile. The land
  cover is of 2019; later changes, burn scars included, are not in it. The app's method page says
  so for every on-demand landscape.
- **Nothing here changes the flag `outside_calibrated_domain`:** it still depends on wind and cell
  size only.

## 4. The cache

### Options for where the rasters live

**S1. A shared directory.** The Compose volume serves the API and the CPU worker, but not the
native GPU worker or the laptop. A sync between them would be a new moving part. Rejected.

**S2. PostgreSQL, as run outputs (recommended).** A table `landscape_files` holds the two
rasters. Every process that needs them copies them into a local cache and checks their SHA-256.
Remote workers need only their database connection, as in ADR-0019.

**S3. Object storage.** A second service and a second credential, rejected for outputs in
ADR-0019 for the same reasons.

### Decision (proposed): S2

**Tables (migration `0008_stored_landscapes.sql`, additive):**
- `landscapes`: `id` (primary key), `kind` (`prebuilt` or `on_demand`), `state`, `zone`, `grid_i`,
  `grid_j`, `name`, `crs`, `rows`, `cols`, `cell_size_m`, origin and bounds, `manifest` (text, not
  jsonb: the exact bytes every worker writes as `manifest.json`, so the `landscape_sha256` that
  the engine records is the same on every worker), `generator_version`, `error`, `client_address`,
  `created_at`, `queued_at`, `started_at`, `finished_at`, `last_used_at`, `attempts`,
  `lease_until`, `lease_token`, `worker_instance_id`, `size_bytes`.
- `landscape_files`: `landscape_id` (foreign key, `ON DELETE CASCADE`), `name` (`elevation.tif` or
  `fuel.tif`, a fixed allowlist), `content` (bytea), `sha256`. Primary key `(landscape_id, name)`.
- `worker_models` gains `serves_stored boolean NOT NULL DEFAULT false` and `builds_landscapes
  boolean NOT NULL DEFAULT false`.
- Fixed and synthetic landscapes stay on disk, as today. They get no row.

**Local copies.**
- **Workers** copy a stored landscape into `WILDFIRE_LANDSCAPE_CACHE_DIR` (default
  `<WILDFIRE_RUNS_DIR>/landscape-cache`) when they claim a run on it, check both SHA-256 values
  against the row, and run the engine on that directory as today. The cache keeps at most
  `WILDFIRE_LANDSCAPE_CACHE_MAX_BYTES` (default 256 MiB, about 200 landscapes); the least recently
  used directory goes first. A mismatch is logged as `landscape_checksum_mismatch`, and the run
  fails with `engine_error`, as an engine landscape error does today.
- **The API** needs only `fuel.tif`, to turn the ignition point into a cell. It reads it from the
  table and keeps the last 32 in memory (8 MiB). It writes nothing to disk; its container stays
  read-only.

**Claims (amends ADR-0019, section 5).** A worker with `serves_stored` claims a run when its
`landscape_id` is in its disk list, **or** names a `ready` row in `landscapes`. A worker on older
code passes only its disk list, so it never claims a run on a stored landscape.

**The budget.**
- **What is free:** 169 GB on the homelab, for PostgreSQL, Docker and the other services on the
  machine (section Context).
- **What this needs:** 1.04 GiB of DEM tiles and about 22 MB of land cover once, plus about
  1.3 MB per stored landscape. All of Bulgaria at G3 would be about 2.5 GB.
- **The limit:** `WILDFIRE_LANDSCAPE_STORE_MAX_BYTES`, default 2 GiB (2,147,483,648), on the sum of
  `size_bytes` of all rows: about 1,600 landscapes. Sources, store and caches together stay under
  4 GB, about 2 % of the free space.
- **Why a limit at all, with 169 GB free:** it bounds what an abuser can make the server store,
  and the time to rebuild after a restore. Disk is not the binding constraint.
- **A floor:** the builder refuses to start a build while its file system has less than
  `WILDFIRE_MIN_FREE_DISK_BYTES` (default 10 GiB) free; the build fails with
  `service_unavailable`. That protects the other services on the machine (ADR-0022).

**Eviction.**
- **When:** before a new build, if the store plus one landscape (1.5 MB is reserved) would exceed the
  budget. Also in the retention sweep, every ten minutes.
- **What may be evicted:** `on_demand` rows in state `ready`, unused for at least
  `WILDFIRE_LANDSCAPE_EVICT_IDLE_H` (default 24) hours, with no run `queued` or `running` on them.
  Least recently used first. `last_used_at` is set by `POST /v1/landscapes` and by `POST /v1/runs`.
- **Never evicted:** `prebuilt` rows, and the fixed and synthetic landscapes on disk.
- **What eviction does:** deletes the row's `landscape_files` and sets the state to `evicted`. The
  row and its manifest stay, so the grid of old runs is still known.
- **Nothing evictable:** the new build is refused (`503`, "Landscape store is full").
- **Races:** `POST /v1/runs` on a stored landscape takes a shared advisory lock on the landscape
  id and checks `ready`; eviction takes the exclusive lock and checks that no run is queued or
  running. So a queued run's landscape cannot disappear under it.

**Runs whose landscape was evicted.**
- Their metadata, outputs and `/result` stay, until output retention (168 hours, ADR-0019).
- A new run there needs the landscape again: `POST /v1/runs` answers `404 landscape_not_found`
  with state `evicted`, and the web app asks `POST /v1/landscapes` for the same point, which
  rebuilds it.
- **A rebuild must give the same bytes.** Same pinned sources, same generator version, one
  GDAL thread: the script already gives byte-identical files on one platform. If the generator
  version is unchanged and a checksum differs, the build fails, `landscape_rebuild_mismatch` is
  logged, and the operator looks (runbook). If the generator version changed (a new release), the
  new checksums replace the old ones. Old runs keep their own `landscape_sha256` in their
  manifest, so their provenance is not lost.

**Backups.** `deploy/backup.sh` leaves out the data of `landscape_files`, as it does for
`run_outputs`. After a restore, a start-up check sets every `ready` row without files to
`evicted`, and the deploy step queues the pre-built areas again.

## 5. The pre-built high-risk areas

### Options

**P1. Chosen by hand from news of large fires.** Quick, but not reproducible and not cited.
Rejected.

**P2. Ranked from cited fire statistics by a script, then reviewed by the maintainer
(recommended).**

### Decision (proposed): P2

- **Count:** 5 to 8 areas, as WIL-158 says. The proposal is 8 candidates, of which the maintainer
  keeps 5 to 8.
- **Unit:** a grid tile of section 3, so a pre-built area is found by the same snapping as any
  click.
- **Candidate sources:**
  - **EFFIS burnt areas database** (European Forest Fire Information System, Copernicus), Shapefile,
    "real-time updated" ([data and services](https://forest-fire.emergency.copernicus.eu/applications/data-and-services)).
    It maps "burnt scars of approximately 30 hectares in size", and since 2018 smaller ones from
    Sentinel-2 ([rapid damage assessment](https://forest-fire.emergency.copernicus.eu/about-effis/technical-background/rapid-damage-assessment)).
    Bulgaria is one of the countries in the European Fire Database
    ([European Fire Database](https://forest-fire.emergency.copernicus.eu/about-effis/technical-background/european-fire-database)).
    **Licence not verified:** the download page links to an "EFFIS Data License" whose text was
    not read. It must be checked and recorded in `docs/data/sources.md` before use. The years
    covered for Bulgaria were not checked either.
  - **NASA FIRMS active fire archive**, VIIRS S-NPP 375 m from 20 January 2012
    ([FIRMS archive download](https://firms.modaps.eosdis.nasa.gov/download/)). The archive needs
    an Earthdata login or an e-mailed code. NASA supports full and open sharing of its data and
    asks for an acknowledgement ([FIRMS FAQ](https://www.earthdata.nasa.gov/faq/firms-faq));
    **the terms were not read on NASA's own pages** (they answered `403` to the fetch). FIRMS
    is already planned as input to A2 (ADR-0029).
  - **Executive Forest Agency (ИАГ) annual forest fire statistics** by regional forest
    directorate. **Not located:** the agency's report pages were not found for this ADR. A
    cross-check only, if found.
- **The method** (`scripts/data/select_prebuilt_areas.py`, new):
  1. For each grid tile whose centre is in Bulgaria, sum the EFFIS burnt area inside its square
     for 2012 to 2025.
  2. Count VIIRS S-NPP detections (standard quality, not near real time) inside the square for the
     same years, **only on cells whose land cover maps to grass, shrub or forest**. Detections on
     cropland are mostly stubble burning, not wildfire; this rule is the project's, not a source's.
  3. Rank by burnt area; break ties by detections.
  4. Take tiles greedily down the ranking, skipping any whose centre is within 15.36 km of a tile
     already taken or of Kresna's centre, until 8 are taken.
  5. Write `docs/data/prebuilt-areas.md`: id, proposed name, centre, burnt area, detections, years,
     and the source files with their SHA-256 (pinned in `data/manifest.json`).
  - If EFFIS's licence does not allow this use, steps 1 and 3 use FIRMS alone, and the page says
    so.
- **Review:** the maintainer reviews that page in its pull request. He may swap an area for a
  reason he states (for example a place the jury knows); the reason goes on the page.
- **Pinning:** the accepted list goes in `data/landscapes/prebuilt.json` (id and name). After the
  first build, each area's raster checksums are committed there too, so a pre-built area is
  pinned like Kresna. A later build that differs fails, as for Kresna.
- **Build:** the deploy step `python -m wildfirebg_api.landscape_store --prebuild` queues every
  listed area that is not `ready`. If an on-demand row already exists for that tile, its `kind`
  becomes `prebuilt`. Pre-built areas do not count against any client's limit.

## 6. Security and abuse

- **No URL from a client.** The request is a point. The builder reads only the pinned local
  volume; it never opens a URL. The API never builds a path from a client's text: a stored id must
  match the pattern of section 3 and exist as a row.
- **The Bulgaria check.**
  - **Source:** Natural Earth Admin 0 Countries 1:10m, version 5.1.1
    ([download page](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-0-countries/)).
    "All versions of Natural Earth raster + vector map data found on this website are in the public
    domain" ([terms of use](https://www.naturalearthdata.com/about/terms-of-use/)). "Natural Earth
    shows de facto boundaries by default" (download page).
  - **Form:** a mask raster of 0.01° cells, rasterised from Bulgaria's polygon with all touched
    cells counted in. So the check accepts points up to about one cell (about 1 km) outside the
    line. That keeps points that the simplified 1:10m line may leave out, such as beaches.
  - **No new dependency:** the mask is made by a new script, `scripts/data/make_bulgaria_mask.py`,
    with rasterio's `rasterize`. It is installed with the landscapes, under `coverage/` in the
    landscape volume (with `coverage.json`, not `manifest.json`, so the listing ignores it), and
    its SHA-256 is pinned in `data/manifest.json`.
  - A row for Natural Earth goes into `docs/data/sources.md`, and a line into `ATTRIBUTION.md`.
- **Bounded work per client** (extends ADR-0028):
  - `WILDFIRE_LANDSCAPE_BUILDS_PER_HOUR`, default 10 new builds per client in a rolling hour.
    Only a request that queues a build counts; asking for a `ready`, `queued` or `building`
    landscape does not. `429 rate_limited`, `Retry-After: 3600`. The client key is that of
    ADR-0028.
  - `WILDFIRE_MAX_QUEUED_BUILDS`, default 20 builds queued from all clients. `503
    service_unavailable`, `Retry-After: 60`.
  - The request limit of ADR-0028 covers the new routes, including polling.
  - One builder computes one build at a time, which bounds the CPU used.
- **Data minimisation.** `landscapes.client_address` is replaced with `forgotten` after
  `WILDFIRE_CLIENT_ADDRESS_RETENTION_HOURS`, as for runs. A landscape row holds no point other
  than its tile, so it does not record where in the tile someone clicked.
- **Database role.** `deploy/sql/worker_role.sql` grants the remote worker role `SELECT` on
  `landscapes` and `landscape_files`, and `UPDATE` of `serves_stored` through its existing
  `worker_models` grant. The builder runs in the Compose project with the owner role, so remote
  workers never write landscapes.

## 7. Rollout and compatibility

- **`kresna` and `synthetic-01` stay** on disk, with their ids, manifests and checksums. They gain
  `kind` and `state` in the listing.
- **Old clients keep working.** The listing keeps every field and adds some; it may hold up to
  eight more items (the pre-built areas). `POST /v1/runs` is unchanged. A client that never calls
  the new routes never sees an on-demand landscape.
- **Manifest.** Stored landscapes write `schema_version` 1 and every field of today's Kresna
  manifest, plus `kind`, `grid_tile` (`{ "zone": 35, "i": 41, "j": 608 }`) and `calibration`
  (`{ "steep_burnable_share": 0.12 }`). The engine ignores fields it does not read, so it does not
  change.
- **Migrations:** only `0008_stored_landscapes.sql`, additive.
- **Order:**
  1. **Release 1, off.** Migration, store, builder, worker support for stored landscapes, the two
     routes. `WILDFIRE_ON_DEMAND_LANDSCAPES=false`. `GET /v1/landscapes/{id}` works for the fixed
     landscapes. Every worker is updated and reports `serves_stored`; the laptop worker after
     `worker_role.sql` is applied again.
  2. **Sources.** `deploy/landscape-sources.sh` on the homelab: about 1.1 GB downloaded once, pins
     verified, land-cover classes checked.
  3. **Pre-built areas.** The selection page is reviewed and merged; the areas are built and their
     checksums committed. They appear in the listing and are found by point, while building is
     still off.
  4. **On.** `WILDFIRE_ON_DEMAND_LANDSCAPES=true`, and the web release with click-anywhere.
- **Turning it off again** stops new builds only. Ready landscapes and runs on them keep working.

### The web app

- A click outside every listed landscape calls `POST /v1/landscapes` with the point. The square is
  outlined from `bounds` at once.
- While `queued` or `building`: the text "Building the area…" (and its Bulgarian translation), with
  the queue position when there is one, in an `aria-live="polite"` region. After 60 seconds:
  "Taking longer than usual".
- On `ready`: the clicked point becomes the ignition point, and the run form is enabled. The app
  does not submit a run by itself.
- On `failed`, or an error answer: the message for its stable code, as today.
- The relief view stays Kresna-only.

## Consequences

- **Good:**
  - A user can simulate at any point in Bulgaria. The pre-built areas answer at once.
  - Runs, idempotency and the run queue do not change. No new error code.
  - Remote workers serve every landscape with only their database connection, as for outputs.
  - Sources stay pinned, and a rebuild proves that it gives the same bytes.
- **Cost:**
  - About 1.1 GB of sources on the homelab, and up to 2 GiB in PostgreSQL.
  - A new Compose service, a migration, two routes, the selection script, the mask script, and
    multi-tile DEM support in the build script, plus the web part. Not yet estimated in Linear.
- **Risk:**
  - **Build time is not measured.** If it is much longer than seconds, the "building" state must
    say so, and the timeouts change in the implementing PR with the measurement.
  - **Edges.** A click is at least 3.84 km from the tile's edge. A fast grass fire reaches it in
    under 20 minutes (240 m/min, ADR-0029's cutoff), so a 12-hour run can be cut by the edge. This
    is the same today for Kresna; the app should say when the burn probability touches the edge.
  - **Fuel outside Bulgaria and in high mountains** comes from the same assumed table. Its error is
    unknown, as for Kresna.
  - **The fire statistics' licence** (EFFIS) is not yet checked. The fallback is FIRMS alone.
  - **More landscapes, one machine.** The homelab already hosts unrelated services (ADR-0022); the
    disk floor and the budget keep this feature from filling the disk.

## What the maintainer is asked to accept

1. **The API (A3):** `POST /v1/landscapes` with a point, `GET /v1/landscapes/{id}`, the states
   `queued`, `building`, `ready`, `failed` and `evicted`, the new fields of the landscape object,
   and runs that refer to stored landscapes by id. Existing error codes only.
2. **The grid (G3, C1):** tiles of 512 × 512 cells of 30 m, centred every 7,680 m in UTM zone 34N
   or 35N, with ids `bg-<zone>n-<i>-<j>`.
3. **The builder (B3) and the sources (R2):** a dedicated builder on the homelab, reading a pinned
   national source set of about 1.1 GB, never a URL. Build timeout 120 s, queued deadline 10
   minutes.
4. **The store (S2):** rasters in PostgreSQL, a budget of 2 GiB, eviction of unused on-demand
   landscapes after 24 hours idle, least recently used first; pre-built areas never evicted.
5. **The limits:** 10 new builds per client per hour, 20 queued builds in all, a disk floor of
   10 GiB.
6. **The pre-built areas (P2):** ranked by a script from EFFIS and FIRMS, reviewed by him, 5 to 8
   areas, pinned like Kresna.
7. **The Bulgaria check** from Natural Earth (public domain), about 1 km tolerant.
8. **The rollout** in four steps, building off until the pre-built areas exist.

### Open questions for the maintainer

1. **Half-tile snapping (G3)** gives each click at least 3.84 km to the edge, at the cost of four
   times as many possible landscapes as G2. Is that the right trade?
2. **The budget of 2 GiB.** With 169 GB free, should the default be larger, or should all of
   Bulgaria (about 2.5 GB) simply be allowed?
3. **EFFIS.** If its licence allows the use, it ranks the areas; otherwise FIRMS alone. Does he
   want to read the EFFIS licence himself, or should the implementing PR record it?
4. **Pre-built areas he wants regardless of rank**, for example for the jury.
5. **Should the app submit the run by itself** when the area becomes ready? The proposal is no.
6. **A point just outside the border** (up to about 1 km) is accepted. Should the check be strict
   instead?
