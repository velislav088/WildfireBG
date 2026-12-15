# On-demand landscapes: implementation plan (ADR-0030)

This plan carries the operational detail of ADR-0030. The ADR holds the decision; where the two
differ, the ADR wins. Names here may change in the implementing PRs without a new ADR, as long as
the behaviour the ADR fixes does not.

## 1. Database (migration `0009_stored_landscapes.sql`, additive)

- `landscapes`: `id` (primary key), `kind` (`prebuilt` or `on_demand`), `state`, `zone`,
  `grid_i`, `grid_j`, `name`, `crs`, `rows`, `cols`, `cell_size_m`, origin and bounds, `manifest`
  (text, not jsonb: the exact bytes every worker writes as `manifest.json`, so
  `landscape_sha256` is the same on every worker), `manifest_sha256`, `generator_version`,
  `error`, `client_address`, `created_at`, `queued_at`, `started_at`, `finished_at`,
  `last_used_at`, `attempts`, `lease_until`, `lease_token`, `worker_instance_id`, `size_bytes`.
- `size_bytes` is the resident size of ADR-0030, section 4: raster bytes when `ready`, one
  landscape's nominal size (1,310,720 bytes of pixels plus TIFF headers) when `queued` or `building`,
  0 when `failed` or `evicted`. It is set in the same statement as each state change.
- `landscape_files`: `landscape_id` (foreign key, `ON DELETE CASCADE`), `name` (`elevation.tif`
  or `fuel.tif`, a fixed allowlist), `content` (bytea), `sha256`. Primary key
  `(landscape_id, name)`.
- `landscape_manifests`: `sha256` (primary key), `manifest` (text), `created_at`. Insert only; no
  role has `UPDATE` or `DELETE` on it.
- `worker_models` gains `serves_stored boolean NOT NULL DEFAULT false` and
  `builds_landscapes boolean NOT NULL DEFAULT false`.
- `deploy/sql/worker_role.sql` grants `wildfire_worker` `SELECT` on `landscapes`,
  `landscape_files` and `landscape_manifests`. Its existing `worker_models` grant covers the new
  columns. The builder runs in the Compose project with the owner role.

## 2. API (`api/wildfirebg_api/`)

- New module `landscape_store.py`: snapping, ids, the resolver order of ADR-0030 section 1, the
  budget check, eviction and the restore step. `landscapes.py` keeps the disk landscapes.
- Settings: `WILDFIRE_ON_DEMAND_LANDSCAPES` (default `false`),
  `WILDFIRE_LANDSCAPE_RETRY_AFTER_FAILURE_S` (3,600), `WILDFIRE_LANDSCAPE_BUILDS_PER_HOUR` (10),
  `WILDFIRE_MAX_QUEUED_BUILDS` (20), `WILDFIRE_LANDSCAPE_STORE_MAX_BYTES` (3 GiB),
  `WILDFIRE_LANDSCAPE_EVICT_IDLE_H` (24), `WILDFIRE_LANDSCAPE_BUILD_TIMEOUT_S` (120),
  `WILDFIRE_LANDSCAPE_QUEUED_DEADLINE_S` (600), `WILDFIRE_MIN_FREE_DISK_BYTES` (10 GiB).
- `Retry-After`: 3,600 for the switch, the client limit and a full store; 60 for the queue cap
  and a missing builder. Messages: "On-demand landscapes are off", "Point is outside Bulgaria",
  "No worker can build this landscape", "Landscape store is full", "Landscape is not ready",
  "Landscape build failed", "No worker could build this landscape".
- `name` of an on-demand landscape: its centre as `"<lat> N, <lon> E"` with three decimals.
- The API reads only `fuel.tif` of a stored landscape (to turn a point into a cell) from the table
  and keeps the last 32 in memory (8 MiB). It writes nothing to disk.
- `last_used_at` is set by `POST /v1/landscapes` and by `POST /v1/runs`.
- Locks: `POST /v1/runs` on a stored landscape takes a shared advisory lock on its id through the
  queue insert and checks `ready`. Eviction takes the exclusive lock and checks for no `queued` or
  `running` run. Run replays (ADR-0017) keep precedence over every landscape check.
- Retention sweep (every 600 s): forget `landscapes.client_address` after
  `WILDFIRE_CLIENT_ADDRESS_RETENTION_HOURS`, and mark stale queued builds failed (housekeeping
  only). The 600 s deadline itself is enforced where it matters: the builder's claim query excludes
  builds queued more than 600 s ago, and `POST /v1/landscapes` and its status read answer such a
  row as failed. A build queued just after a sweep therefore cannot wait 1,200 s or be claimed late.

## 3. Builder and workers

- Compose service `landscape-builder`, same image as `worker-cpu`, command
  `python -m wildfirebg_api.worker --landscape-builds`. It mounts the `landscape-sources` volume
  read-only and needs `WILDFIRE_BUILD_LANDSCAPES=1` and `WILDFIRE_LANDSCAPE_SOURCES_DIR`, whose
  pins it verifies at start. It reports `builds_landscapes` each heartbeat; the API needs one seen
  in the last 45 s.
- Free-disk check: `statvfs` on a read-only bind mount of a directory on the host file system
  that holds Docker's volumes (`WILDFIRE_DISK_CHECK_PATH`). Never `/tmp`.
- The build runs `make_bulgaria_landscape.py --grid-tile <id> --sources-dir <dir>` as a
  subprocess in a temporary directory, with one GDAL thread. The script gains multi-tile DEM
  windows (mosaic before reprojection, as ADR-0027 described) and generator version `1.1.0`.
  `--tile kresna` keeps its bytes.
- Lease and attempts as runs: `WILDFIRE_LEASE_SECONDS` (45), renewal every third,
  `WILDFIRE_MAX_ATTEMPTS` (3).
- Rebuild check: if `generator_version` is unchanged and a checksum differs from the row's or the
  committed pre-built list's, the build fails and logs `landscape_rebuild_mismatch`.
- Workers: `WILDFIRE_LANDSCAPE_CACHE_DIR` (default `<WILDFIRE_RUNS_DIR>/landscape-cache`), at most
  `WILDFIRE_LANDSCAPE_CACHE_MAX_BYTES` (256 MiB), least recently used first. A mismatch logs
  `landscape_checksum_mismatch`. Workers report `serves_stored`.

## 4. Data scripts

- `deploy/landscape-sources.sh`: downloads the 28 DEM tiles and the D2 window once into the
  `landscape-sources` volume, verifies every pin, lists the land-cover classes in the window and
  stops on a class missing from `LAND_COVER_TO_FUEL`.
- `scripts/data/enumerate_tiles.py`: every tile an accepted point can snap to, from the mask, in
  both zones. Writes the count, the byte total and each tile's transformed envelope; the sources
  script uses the envelopes for its coverage check. If the total does not fit 3 GiB, raise the
  default in the same PR.
- `scripts/data/make_bulgaria_mask.py`: Natural Earth 1:10m v5.1.1, 0.01° cells, all touched, with
  rasterio's `rasterize`. Installed under `coverage/` in the landscape volume with
  `coverage.json`, not `manifest.json`, so the listing ignores it. SHA-256 in
  `data/manifest.json`; a row in `docs/data/sources.md` and a line in `ATTRIBUTION.md`.
- `scripts/data/select_prebuilt_areas.py`:
  1. Record the EFFIS Data License and FIRMS terms in `docs/data/sources.md` first.
  2. For each tile with its centre in Bulgaria, count VIIRS S-NPP standard-quality detections on
     cells whose land cover maps to grass, shrub or forest (cropland detections are mostly stubble
     burning; the project's rule). Only if step 1 found that the EFFIS licence permits this use,
     also sum the EFFIS burnt area in the tile's square, 2012 to 2025.
  3. Rank by burnt area, ties by detections. **FIRMS-only fallback:** if the EFFIS licence does not
     permit the use, EFFIS is not downloaded or read at all; rank by detections alone, ties by
     tile id, and `docs/data/prebuilt-areas.md` says the ranking is FIRMS only. Take tiles greedily, skipping any whose centre is
     within 15.36 km of one taken or of Kresna's centre, until 8.
  4. Write `docs/data/prebuilt-areas.md` (id, name, centre, area, detections, years, source
     SHA-256 values). The accepted list goes in `data/landscapes/prebuilt.json`; checksums are
     added after the first build.

## 5. Web (`web/`)

- Start with the `frontend-design` skill and `web/DESIGN.md` tokens.
- Replace the `insideBounds` coverage check in `App.tsx` with `POST /v1/landscapes` for every
  real-terrain click. `synthetic-01` moves to an explicit demo choice.
- Outline the square from `bounds` at once. Poll `GET /v1/landscapes/{id}` every 2 s while
  `queued` or `building` (30 requests a minute).
- Text "Building the area…" with the queue position, in an `aria-live="polite"` region; after
  60 s, "Taking longer than usual". Bulgarian translations for both.
- The auto-run switch: off by default, stored in `localStorage`. On `ready` with it on, submit the
  run; with it off, enable the run form.
- On `failed` or an error answer: the message for the stable code, as today. Show
  `steep_burnable_share` next to the result, and on the method page say that the land cover is
  of 2019 and that grid north is used (bound 2.3°).

## 6. Documents

- `docs/api.md`: the two routes, the new fields, the resolver order.
- `docs/model/spread-model.md`: the grid-north limitation and its bound.
- `docs/model/benchmarks.md`: build time on the homelab, and PostgreSQL size after a fill
  (`pg_total_relation_size` of the three tables).
- `docs/deployment-operations.md`: the restore step (mark rows without rasters `evicted`, then
  `python -m wildfirebg_api.landscape_store --restore-rebuild` before workers start), and the
  pre-build command `python -m wildfirebg_api.landscape_store --prebuild`.
- `deploy/backup.sh`: add `--exclude-table-data=public.landscape_files`.

## 7. Release order

1. Release 1, building off: migration, store, builder, worker support, the two routes. Every
   worker updated and reporting `serves_stored`; the laptop after `worker_role.sql` is re-applied.
2. Sources: `deploy/landscape-sources.sh` on the homelab, pins verified, coverage checked.
3. Pre-built areas: the selection page reviewed and merged, the areas built, checksums committed.
4. `WILDFIRE_ON_DEMAND_LANDSCAPES=true` and the web release.

## 8. Tests

Snapping and ids at both zones and the seam; the worked example `bg-35n-041-608`; the resolver
order, including the switch off with a ready row; the border mask at 1 km; the budget with
reservations; eviction never touching a row with a queued run; restore rebuilds; byte-identical
rebuilds; Kresna's bytes unchanged; old clients on the listing.
