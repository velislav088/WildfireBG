# ADR-0030: Landscapes on demand anywhere in Bulgaria, with pre-built high-risk areas

- **Status:** Accepted on 24 December 2026 by the maintainer (WIL-171), after three Codex reviews on
  PR #223, the last with no new findings.
- **Date:** 2026-12-11, revised 2026-12-15 after review and the maintainer's answers of 11 December
- **Deciders:** The maintainer accepts or rejects.
- **Amends:** ADR-0019, section 5 (a worker may also claim runs on landscapes stored in
  PostgreSQL). **Extends:** ADR-0028 (new limits), ADR-0014 and ADR-0016 (the listing gains
  fields). Changes `docs/api.md` (two routes, new fields) and adds manifest fields.
- **Replaces:** the draft ADR-0027 (branch `feat/T-068-national-tiles`, never merged).
- **Related:** WIL-158 (the feature), WIL-171 (this revision), ADR-0009, ADR-0017, ADR-0022,
  ADR-0029. Plan: `docs/plans/2026-12-15-WIL-171-on-demand-landscapes.md`.

## Context

WIL-158 approved the feature: *click any point in Bulgaria and simulate there*. Read from
`origin/main` (39f1166):

- **One real landscape, built by hand.** `scripts/data/make_bulgaria_landscape.py` knows only
  `kresna` (line 108): 512 × 512 cells of 30 m in UTM, from Copernicus DEM GLO-30 (D1) and Land
  Cover 100 m, epoch 2019 (D2), pinned by SHA-256 in `data/manifest.json`. A window that crosses
  a whole degree stops the build (line 320).
- **Landscapes are directories on each machine.** A worker claims only runs on landscapes in its
  own checked list (`api/wildfirebg_api/queue.py:220`), re-read every 600 s (`settings.py:83-84`).
  A landscape built on one machine does not reach the others.
- **Size.** The two rasters hold 1,310,720 bytes of pixels; Kresna's directory uses 1.3 MB.
- **The engine** records the manifest's SHA-256 in each run as `landscape_sha256`
  (`sim/src/cli.cpp:250`).
- **Wind uses grid north.** `wind_cos_theta()` measures `toward_deg` against raster rows and
  columns (`sim/include/wildfire/model.hpp:110-117`); `precompute()` passes the request's value
  unchanged (`sim/src/precompute.hpp:61,71`).
- **The homelab** has 169 GB free on one file system for home and Docker (`df -h`, 11 December).

**ADR-0027** proposed the same grid, built for the whole country ahead of time as directories on
disk, and was never accepted. This ADR keeps its grid and build rules (every DEM tile a window
touches is mosaicked before bilinear resampling, land cover uses nearest neighbour, no invented
terrain). It builds a tile when first asked for, stores it in PostgreSQL, and takes the border
from Natural Earth instead of geoBoundaries. The ADR-0027 branch is closed unmerged; its number
stays unused.

## Decision

### 1. The API

A client asks for the landscape at a point, then runs on it by id. Runs do not change.

**`POST /v1/landscapes`**, body `{ "point": { "lat": …, "lon": … } }`, strict like `POST /v1/runs`.
The API answers in this order:

1. **Outside Bulgaria** (section 2): `422 ignition_outside_landscape`, `details: { "coverage":
   "bulgaria" }`. This check comes first, for every kind of landscape.
2. **A fixed or pre-built landscape in state `ready` contains the point** at least 128 cells
   (3,840 m) from every edge: `200` with it; the nearest centre wins. `synthetic-01` never
   qualifies.
3. **The snapped tile has a row:** `ready` gives `200`; `queued` or `building` gives `202`;
   `failed` less than an hour ago gives `200` with its `error`. The on-demand switch does not
   change these answers.
4. **Anything else queues a build.** Checked in order: building is off (`503
   service_unavailable`); the client's build limit (`429 rate_limited`); the queue cap, a live
   builder and the store budget (each `503 service_unavailable`). Then `202`.

**`GET /v1/landscapes/{id}`** returns one landscape of any kind and never starts a build. An id
that is unknown or never asked for is `404 landscape_not_found`.

**The landscape object** has one shape everywhere. New fields: `kind` (`synthetic`, `fixed`,
`prebuilt`, `on_demand`); `state` (`queued`, `building`, `ready`, `failed`, `evicted`; fixed and
synthetic are always `ready`); `queue_position` while `queued`; `error` while `failed`;
`steep_burnable_share`, the share of burnable cells steeper than 20° that ADR-0029 publishes.
`rows`, `cols`, `cell_size_m`, `origin` and `bounds` follow from the id, so the map can outline
the square before the build ends.

**`GET /v1/landscapes`** keeps its shape and does not list on-demand landscapes.

**Runs.** `POST /v1/runs` is unchanged; its `landscape_id` may name a stored landscape. One not
`ready` is `404 landscape_not_found` with `details: { "state": … }`. ADR-0029's live-worker check
counts only workers that serve stored landscapes. A result stays readable after eviction, while
its outputs are retained, because the row keeps the grid. **No new error code.**

### 2. The grid, the coordinates and the border

- **Zone:** UTM 34N (EPSG:32634) below 24.0° E, else 35N (EPSG:32635). Kresna is in 34N.
- **Snapping (half-tile grid):** with easting `E` and northing `N` in that zone,
  `i = floor(E / 7680 + 0.5)`, `j = floor(N / 7680 + 0.5)`. The tile is 512 × 512 cells of 30 m
  centred on `(7680 i, 7680 j)`. Tiles overlap by half, so a point is at least 3,840 m from every
  edge of its tile. 7,680 = 256 × 30, so corners lie on the 30 m grid.
- **Id:** `bg-<zone>n-<iii>-<jjj>`, pattern `^bg-3[45]n-[0-9]{3}-[0-9]{3}$`; 42.1234 N, 24.7468 E
  gives `bg-35n-041-608`. No id reaches a path without matching the pattern.
- **Size** stays 512 × 512, the API's `WILDFIRE_MAX_GRID_CELLS` (`settings.py:97-98`).
- **The Bulgaria check** uses a pinned mask of 0.01° cells from Natural Earth Admin 0 Countries
  1:10m, version 5.1.1 (public domain), every touched cell counted in. It accepts points up to
  about 1 km outside the line.
- **A tile may cross the border and the sea.** Foreign ground uses the same sources and model.
  Sea takes height 0, as the DEM documents; sea and permanent water are not burnable, so a click
  there gets `422 ignition_not_burnable`.
- **Reach.** Per axis a tile's edge is at most 11.52 km from the point; a corner up to 16.29 km.
  Source preparation enumerates every tile an accepted point can snap to, transforms each
  envelope, and stops if the pinned sources miss any part.

**Wind direction: the grid-north error is accepted.** The engine applies `toward_deg` from grid
north; users and weather sources give true north. The difference is the meridian convergence
`γ = atan(tan Δλ · sin φ)`. In Bulgaria `Δλ` ≤ 3.2° from the central meridian (a tile reaches
0.14° past 24° E) and `φ` ≤ 44.4°, so `|γ|` < 2.3°. Kresna has 1.4° today. Converting bearings
would change every Kresna result and its pinned tests for that bias, so they are not converted.
`docs/model/spread-model.md` states the limitation and the bound.

### 3. The builder and the sources

- **A dedicated builder on the homelab** (always on, ADR-0022) claims builds, never runs, from
  PostgreSQL, with the claims, leases and attempts of runs (ADR-0009, ADR-0019).
- **A pinned national source set, prepared once:** the 28 DEM tiles from N41 to N44 and E022 to
  E028 (1,113,928,795 bytes, `HEAD` requests, 11 December) and one D2 window around Bulgaria
  (about 22 MB, estimated), each pinned in `data/manifest.json`. A land-cover class that the fuel
  table does not map stops preparation.
- **A build never opens a URL.** It reads only the pinned local sources.
- **Limits:** an attempt is killed after 120 s; a build queued over 600 s fails with
  `service_unavailable`. The deadline holds exactly: an expired build is never claimed, and a
  status read reports it failed, whatever a periodic sweep has done. Build time is not measured; the implementing PR measures it on the
  homelab and sets these values from it.
- **Success is one transaction:** rasters, manifest and state `ready`, under one lease token.

### 4. Storage, budget and eviction

- **Rasters live in PostgreSQL**, like run outputs. Each process copies a stored landscape to a
  local cache and checks both SHA-256 values; a mismatch fails the run with `engine_error`.
- **Claims (amends ADR-0019, section 5).** A worker that serves stored landscapes claims a run if
  its landscape is in its disk list **or** is a `ready` stored row. Older workers never claim one.
- **Fixed and synthetic landscapes stay on disk,** unchanged.

**The budget covers all of Bulgaria.** A row's resident size is its raster bytes when `ready`,
one nominal landscape (1.31 MB) when `queued` or `building`, and 0 when `failed` or `evicted`. A
build is refused when the sum plus one reservation would exceed 3 GiB. About 2,150 tiles are
reachable from accepted points (estimate: 1,882 by area, plus the border band and the zone seam),
about 2.8 GB. The implementation enumerates them; if they do not fit, the default rises to fit.

**Physical disk use is larger.** PostgreSQL adds per-value overhead, keeps deleted rows' space for
reuse rather than returning it, and writes WAL. The plan allows twice the budget, 1 GB of WAL and
1.1 GB of sources: under 9 GB, about 5 % of the free space, measured after a fill in the
implementing PR. The builder starts no build while the file system that holds PostgreSQL's data
has under 10 GiB free; it never measures a tmpfs such as `/tmp` (`deploy/docker-compose.yml:82,105`).

**Eviction guarantees.**

- It runs only when a new build would exceed the budget; normal use never triggers it.
- Only `on_demand` rows in state `ready`, unused for 24 hours, with no run `queued` or `running`,
  least recently used first. Asking for a landscape or running on it is use.
- `prebuilt` rows and the fixed and synthetic landscapes are never evicted.
- It deletes the rasters and keeps the row. A run submission and an eviction of the same
  landscape exclude each other. If nothing can be evicted, the build gets `503`.

**A rebuild gives the same bytes** for the same pinned sources and generator version; a different
checksum fails the build and alerts the operator. A new generator version may change bytes.

**Provenance.** Every manifest ever stored is kept in an append-only table keyed by its SHA-256, so
a run's `landscape_sha256` always names a readable manifest, even after a newer generator.

**Restore.** Backups leave out the rasters, as they leave out run outputs. A restore marks stored
rows without rasters `evicted`, then, before any worker starts, queues a rebuild for each
pre-built area and each landscape a `queued` or `running` run names. A run whose landscape is not
ready in time fails under the existing queued deadline.

### 5. The pre-built high-risk areas

- **5 to 8 grid tiles,** as WIL-158 says, found by the same snapping, never evicted, with
  checksums committed like Kresna's.
- **Ranked by a script, then reviewed by the maintainer.** No area is added regardless of rank. He
  may swap one for a stated reason, recorded with the list.
- **Sources:** the EFFIS burnt areas database (Copernicus, burnt-area polygons) and the NASA FIRMS
  VIIRS S-NPP 375 m archive, counted only on burnable land cover.
- **The EFFIS licence check is a precondition.** The implementing PR reads the EFFIS Data License
  and records it in `docs/data/sources.md` before using the data; if it forbids this use, the
  ranking uses FIRMS alone and says so. The same PR records the FIRMS terms.

### 6. Limits and abuse

- **No URL from a client.** The request is a point; a stored id must match the pattern and exist.
- **Per client** (ADR-0028's key): 10 new builds in a rolling hour; asking for an existing
  landscape does not count. **In all:** 20 builds queued, one build at a time. ADR-0028's request
  limit covers the new routes.
- **Data minimisation.** A row keeps the client's address only as long as a run does
  (`settings.py:117`), and no point but its tile.
- **Remote workers** read stored landscapes and never write them.

### 7. Rollout and the web app

- `kresna` and `synthetic-01` keep their ids, manifests and checksums. Old clients keep working:
  the listing gains fields and up to eight items, and runs are unchanged.
- A stored manifest has `schema_version` 1 and Kresna's fields, plus `kind`, `grid_tile` and
  `calibration`, which the engine ignores. The migration is additive.
- Building starts off. It is turned on only when every worker serves stored landscapes, the
  sources and mask are verified, and the pre-built areas are `ready`. Turning it off stops new
  builds only.
- **On real terrain every click goes through `POST /v1/landscapes`.** The app stops deciding
  coverage from a display rectangle (`web/src/App.tsx:131`), which ADR-0016 calls a display
  envelope, not authoritative. So a click near Kresna's edge gets a tile with the full margin.
  `synthetic-01` becomes an explicit demo choice.
- When the landscape is ready, the clicked point becomes the ignition point. The app runs by
  itself only if the user turned that switch on; it is off by default and remembered in the
  browser.
- **Out of scope:** an "experiments" menu for unusual runs, and the 3D relief (Kresna only).

## Consequences

- **Good:** any point in Bulgaria can be simulated; pre-built areas answer at once. Runs,
  idempotency and error codes do not change. Sources stay pinned, and a rebuild proves its bytes.
- **Cost:** up to about 9 GB on the homelab, a builder service, a migration, two routes, a ranking
  script, a mask script, multi-tile DEM support and web changes.
- **Risk:** a fast grass fire (240 m/min, ADR-0029's cutoff) crosses the 3.84 km margin in 16
  minutes, so a long run can reach the edge, as on Kresna today. Fuel abroad and in high
  mountains comes from the same assumed table and 2019 land cover. Build time, the EFFIS licence
  and the wind bias are covered above.

## Alternatives considered

- **API:** a separate `/v1/areas` resource is a second word for a landscape. A run at a point with
  an implicit build adds a run state and counts build time in the run's deadline.
- **Builder:** building in the API's request holds a CPU per click, and the API's container is
  read-only. Building on every worker puts 1.1 GB of sources on each, the laptop included.
- **Sources:** downloading per build puts the network in every click's path.
- **Grid:** a square centred on the click shares nothing; tiles without overlap let a click land
  on an edge.
- **Coordinates:** one national system (EPSG:7801 or 3035) removes the UTM zone seam but not the
  grid-north error: meridian convergence at Kresna is about -1.6° in EPSG:7801 and +9.3° in
  EPSG:3035, against +1.4° in UTM 34N (computed with PROJ). It also adds a second kind of landscape
  next to Kresna's UTM.
- **Storage:** a shared directory does not reach the GPU worker or the laptop without a new sync;
  object storage adds a service and a credential (ADR-0019).
- **Build every tile ahead (ADR-0027):** nothing works until the whole country is built, and a
  generator change rebuilds every tile. This design still lets the operator queue every tile.
- **geoBoundaries gbOpen (ADR-0027):** usable, but with CC BY 4.0 credit duties; Natural Earth is
  public domain, and the 1 km tolerance covers its simplified line.
- **Pre-built areas chosen by hand** from news: not reproducible and not cited.

## The maintainer's answers of 11 December

Half-tile grid: yes (section 2). Budget: all of Bulgaria, about 3 GB (section 4). Areas pre-built
regardless of rank: none (section 5). Running as soon as the map is ready: an opt-in switch, off
by default, remembered in the browser (section 7). Points up to about 1 km outside Bulgaria:
accepted (section 2). The EFFIS licence: checked in the implementing PR (section 5). An
"experiments" menu is a separate idea.

## The maintainer's answers of 24 December

- **Build every tile once?** Decided after the build time is measured, as proposed. The budget fits
  the country, so the operator could then queue all about 2,150 tiles and every click would answer
  at once. Until that decision, tiles are built on demand.
- **Wind direction:** it stays on grid north, with the error accepted in section 2.
