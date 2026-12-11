# HTTP API (contract v1)

The base path is `/v1`. Request bodies and responses use JSON except for the
TIFF downloads. On the API service, FastAPI serves the OpenAPI JSON at
`/openapi.json` and Swagger UI at `/docs`. The
[contract test](../api/tests/test_contract.py) compares this page's methods,
paths and stable error codes with the generated schema. It also checks
submission status, shared 503 responses and the landscape bounds schema.

Changing this contract needs an ADR and maintainer approval.

## Conventions

- Errors use one shape: `{ "error": { "code": "invalid_request", "message": "...", "details": {} } }`.
  The frontend translates the stable `code`. The `message` is in English.
- Timestamps are ISO 8601 UTC.
- The API requires no authentication. See the [security policy](../SECURITY.md).
- `WILDFIRE_RATE_LIMIT_PER_HOUR` limits new runs per client address in a
  rolling hour (default 30). At the limit, the API returns `429 rate_limited`
  with `Retry-After: 3600` in seconds.
- A client is one IPv4 address or one IPv6 `/64` network.
- `WILDFIRE_REQUEST_LIMIT_PER_MINUTE` limits requests of any kind per client
  (default 1,800 a minute). Above it, the API returns `429 rate_limited` with
  `Retry-After` in seconds.
- When `WILDFIRE_MAX_QUEUED_RUNS` runs are queued (default 100), `POST /v1/runs`
  returns `503 service_unavailable` with `Retry-After: 60`.
- Each run is pinned to the model version of the API's engine config (ADR-0029). When no
  worker of that model version that serves the requested landscape has reported in the last
  45 seconds, `POST /v1/runs` returns `503 service_unavailable` with `Retry-After: 60` and
  the message "No worker can take this run". An unknown landscape is still
  `404 landscape_not_found`. `WILDFIRE_REQUIRE_CAPABLE_WORKER=false` turns this check off,
  for setups without workers such as tests.
- A run over 1,000 steps also needs a live GPU worker: one whose `WILDFIRE_ENGINE_DEVICE` is
  `cuda` or `auto` (ADR-0029 item 13). Without one, `POST /v1/runs` returns the same `503`.
  CPU workers never claim such a run, and under `auto` it runs on CUDA only, without the CPU
  fallback.
- The database enforces this, as it enforces the model (migration 0008). In its claim a worker
  declares its device and the feature level `time-1` (it passes the step cap to the engine and
  stores horizon outputs). A run over 1,000 steps starts only on a worker that declared `cuda`
  or `auto`, and a run with request `schema_version: 2` or `horizons_min` only on one that
  declared `time-1`. Workers on code from before this change declare neither: they keep
  ordinary short runs, and their claim of such a run is refused (`WF002`). Both fences check
  every entry into `running`, whatever state the run comes from.
- **Rollout order for this release.** Update every worker first: the homelab GPU worker, the
  laptop site worker and the CPU worker service, each with its engine. Update the API last.
  Why: only the new API creates runs over 1,000 steps or with horizons. An older worker always
  claims the oldest run of its model, so if such a run reached it, the database would refuse
  the claim, and the worker would try the same run again and again and take no other run until
  an updated worker took that one. With every worker updated before the API, no such run exists
  while an older worker still runs. Do not roll a worker back past this release while the API
  stays on it.
- A run still `queued` after `WILDFIRE_QUEUED_DEADLINE_S` (default 1,800 seconds, counted
  from when it was last queued) becomes `failed`, with error code `service_unavailable`
  and the message "No worker could take this run", as soon as the API looks at it again:
  a status request for that run, or any new submission.
- OpenAPI lists the shared error response model for `404`, `409`, `422`,
  `429` and `503`. The error code identifies the cause.

## Endpoints

### `GET /v1/health`

Example `200` response:

```json
{"status":"ok","engine_version":"0.2.0","database":"ok","engine_device":"cpu"}
```

Returns `503 service_unavailable` when the database or engine version check fails.

Optional `engine_device` reports the configured policy: `cpu` (default), `cuda`,
or `auto`. This reports configuration only. See [ADR-0015](decisions/ADR-0015-api-engine-device.md).

### `GET /v1/landscapes`

Returns the configured landscapes that have a manifest and both rasters. A
fresh local stack provides `synthetic-01`. Kresna Gorge appears after its
rasters are built. If no landscapes are available, `items` is empty.

Example from the generated synthetic landscape, with rounded coordinates:

```json
{
  "items": [
    {
      "id": "synthetic-01",
      "name": "synthetic-01",
      "rows": 512,
      "cols": 512,
      "cell_size_m": 30,
      "origin": { "lat": 41.97663, "lon": 24.58601 },
      "bounds": { "south": 41.83841, "west": 24.58601, "north": 41.98038, "east": 24.77607 },
      "time_step_s": 12
    }
  ]
}
```

`time_step_s` is the number of seconds one simulation step stands for on this
landscape under the API's model (ADR-0029 item 10). A schema 1 model config gives
its fixed `time_step_s` (12 for model 0.3), a schema 2 config gives
`step_s_per_m × cell_size_m` (6 s on a 30 m grid for model 0.4). A run's own
manifest reports the same value. A client can turn hours into steps with it, or
send `horizon_min` instead.

`origin` is the north-west corner of the top-left cell, in degrees (WGS 84).
Rows run south and columns run east. It is the same point as `grid.origin` in
the run result. See [ADR-0014](decisions/ADR-0014-landscape-origin.md).

`bounds` is a read-only WGS 84 envelope `{south, west, north, east}` in degrees,
covering the outer grid edges. Kresna uses `bounds.lonlat` from its tile manifest
(in manifest order west, south, east, north). Older synthetic manifests without
that field use the envelope of all four raster corners. The projected grid may
be rotated relative to latitude and longitude. The envelope is for display.
Ignition validation uses the raster cell transform. See [ADR-0016](decisions/ADR-0016-landscape-bounds.md).

### `GET /v1/workers`

Returns `200 {"items":[]}` when no publicly named worker has announced itself.
Otherwise each item has `name` (the explicitly configured public name), `device`
(`cpu`, `cuda:<device name>`, or null until verified), `state` (`online`, `busy`,
or `offline`), `last_seen_at` (UTC timestamp), `heartbeat_age_s` (non-negative
seconds), `offline_since` (UTC timestamp or null), `completed_runs` (non-negative
integer), and `median_run_ms` (non-negative milliseconds or null without successful
runs with a verified runtime). The median uses the engine manifest's `runtime_ms`,
not elapsed run duration; unknown runtimes are excluded. Items are ordered by public name. Only workers seen in the last seven days
are listed. Completion metrics cover retained run records, including successful
runs whose outputs have expired, and exclude failures and abandoned attempts.
Metrics group by the public name captured on each run; renaming a worker starts
a separate public history and does not relabel its earlier runs.

A worker is offline when its heartbeat is at least 45 seconds old;
`offline_since` is `last_seen_at` plus 45 seconds. Otherwise it is busy if it holds
an unexpired lease on a running run, and online if idle. Heartbeats occur every
15 seconds. Responses may be cached for at most five seconds per API process;
therefore stopping a worker is reflected within about a minute.

Only explicitly configured public names are exposed. Internal worker names,
hostnames, addresses, ports, lease tokens and connection strings are never returned.
Unknown device is null rather than a configured device policy. Database failure
returns `503` with `code: service_unavailable`.

### `GET /v1/stats`

Returns `200` with `computed_runs` and `members_simulated` (non-negative integers),
`queue_length` (the number of runs currently queued), and `devices` (an array
ordered by device, with the null device last). Each device item has `device`
(`cpu`, `cuda:<device name>`, or null for unknown legacy data), `computed_runs`,
`members_simulated`, and `share` (that device's computed runs divided by all
computed runs, or zero when there are none). An empty database returns zero counts
and an empty devices array.

Totals count each successful run once, including after output expiry; failed runs
and abandoned attempts contribute nothing. Member totals sum validated
`ensemble_completed` from engine manifests, not requested ensemble sizes; missing
or invalid legacy counts contribute zero members, while their runs still count.
They cover retained run records, not deleted history. Legacy successful runs with unknown device count in the null
device group. Responses may be cached for at most five seconds per API process.
Database failure returns `503` with `code: service_unavailable`.

### `POST /v1/runs`

Submits a simulation and creates a run in state `queued`.

For retries, send one optional case-sensitive `Idempotency-Key` of 1–128
visible ASCII characters without spaces. Generate a fresh random key for each
intended run. Keys have a global namespace independent of client address.
For 24 hours after the first accepted submission, the same key and normalized
payload return `202` with the same run ID, seed and self link, and its current
state. JSON property order and equivalent numeric representations do not matter.
An omitted seed and a null seed are equivalent. A replay queues no second run,
assigns no new seed and uses no submission allowance. It works even if the
landscape is offline. The window is fixed. Completed and failed runs can also
be replayed.

A different valid payload under an unexpired key returns `409 invalid_request`.
Malformed or duplicate headers return `422 invalid_request`. Rejected
submissions reserve no key. After expiry, a key may create a new run.
The body and schema limits still apply to retries. The CORS allowlist permits
the header. Migration `0002_idempotency.sql` adds the key reservations.
See [ADR-0017](decisions/ADR-0017-run-idempotency.md).

```json
{
  "landscape_id": "synthetic-01",
  "ignition": { "lat": 41.90787, "lon": 24.67873 },
  "wind": { "speed_ms": 6.0, "toward_deg": 225.0 },
  "ensemble_size": 500,
  "max_steps": 400
}
```

- `ignition.lat` is between -90 and 90 degrees and `ignition.lon` between
  -180 and 180 degrees, inclusive. The API converts the point to a cell.
  It returns `422 ignition_outside_landscape` or `422 ignition_not_burnable`
  when that cell cannot be used. An unknown landscape returns
  `404 landscape_not_found`.
- The API picks the seed server-side and returns it. Clients may supply
  `seed` only when `WILDFIRE_ENV=development`. It is an integer from 0 through
  2⁶⁴ − 1.
- The run's length is either `max_steps` (simulation steps) or `horizon_min`
  (simulated minutes, an integer from 1 to 720), never both and never neither
  (ADR-0029 item 10). The API turns `horizon_min` into
  `max_steps = ceil(horizon_min × 60 / time_step_s)` with the landscape's
  `time_step_s`. The stored and echoed `request` keeps what was sent, with
  `horizon_min`, so an idempotent replay compares the same thing even when the
  landscape is offline.
- The cap is 12 hours of simulated time: `horizon_min` at most 720, and
  `max_steps` at most `ceil(720 × 60 / time_step_s)`, so 7,200 steps at 6 s and
  3,600 at 12 s, and never above the engine's 50,000. A worker passes the same
  cap, computed per run from its own config and the landscape, to the engine as
  `--max-steps`. `WILDFIRE_ENGINE_TIMEOUT_S` (default 120 s) still bounds each run.
- `horizons_min` is optional: a list of 1 to 6 integers, each at least 1,
  strictly increasing, each within the run's length
  (`minutes × 60 ≤ max_steps × time_step_s`). For each horizon the run gives
  `burn_probability_<minutes>min.tif`, the fraction of members in which the
  cell ignited within that many minutes (ADR-0029 item 9).
- The engine request uses `schema_version: 2` only for a run with horizons or
  over 1,000 steps. Other runs are sent exactly as before.
- `ensemble_size` is an integer from 1 to 2,000. `wind.speed_ms` is 0 to 30 m/s. `wind.toward_deg` is 0 to 360
  degrees clockwise from north, in the direction the wind blows. Both wind
  ranges are inclusive.
- `WILDFIRE_MAX_ENSEMBLE` can set a lower cap. `WILDFIRE_MAX_GRID_CELLS` caps
  the length of either grid dimension (default 512).
  `WILDFIRE_MAX_REQUEST_BODY_BYTES` caps the HTTP body (default 65,536).
  Exceeding these caps or the schema maximum for ensemble size, steps or
  wind speed returns `422 limit_exceeded`. Other schema violations, including
  unknown fields, return `422 invalid_request`.
- Time errors: `horizon_min` above 720, `max_steps` above the cap, or more than
  6 horizons return `422 limit_exceeded`. Both or neither of `max_steps` and
  `horizon_min`, a `horizon_min` or horizon below 1 or not an integer, an empty
  or unsorted `horizons_min`, or a horizon past the end of the run return
  `422 invalid_request`.

Response `202`:

```json
{
  "id": "run_0123456789abcdef0123456789abcdef",
  "state": "queued",
  "seed": 918273,
  "links": { "self": "/v1/runs/run_0123456789abcdef0123456789abcdef" }
}
```

### `GET /v1/runs/{id}`

Returns run metadata: `id`, `state` (`queued`, `running`, `succeeded`, `failed`,
`expired`), `created_at`, `started_at`, `finished_at`, `request`, `error`, and
`seed`. The start and finish timestamps can be null. The `error` field is null
or an object with `code`, `message` and `details`.

An unknown or malformed ID returns `404 run_not_found`. Run IDs start with
`run_` followed by 32 lowercase hexadecimal characters. A succeeded run becomes
`expired` when its outputs are removed after the retention period.

Optional `device` reports the actual device from a succeeded run's stored
manifest: `cpu` or `cuda:<device name>`. The field is omitted if the run has
another state or the stored manifest lacks a valid device.
See [ADR-0015](decisions/ADR-0015-api-engine-device.md).

`worker` is the public name captured by the worker that claimed the current attempt,
or null when no public name was configured or the run predates public telemetry.
It never contains the internal worker name. While queued, `queue_position` is a
one-based position ordered by `created_at`, then `id`; it is omitted in all other
states. Position describes queue order, not a promise of claim order: workers may
serve different landscapes and have different claim delays. Requeued runs have
null `worker` until claimed again.

`queue_wait_ms`, `run_duration_ms`, and `total_duration_ms` are non-negative
milliseconds, or null until the corresponding timestamps exist. Queue wait is
from creation to the current attempt's start; run duration is from that start to
finish; total duration is from creation to finish, including earlier attempts.
Every terminal run (`succeeded`, `failed`, or `expired`) has all three timings when
its timestamps are available. For a terminal run that never started, queue wait
equals total duration and run duration is zero. Legacy rows missing timestamps
return null timings. Run duration includes lease-expiry detection for an abandoned
final attempt; it is elapsed time, not measured engine compute time.

A succeeded run also has `time_step_s` (seconds per step), `time_basis` (what
the time rests on, `calibrated-0.4` or `approximate-grass-12s`) and
`outside_calibrated_domain` (`true` when the wind or the cell size is outside the
calibration, so the time is unreliable). They come from the stored manifest
(ADR-0029 items 10 and 11):

- A manifest without `model_version` belongs to a run from before ADR-0029. It
  is served with `time_step_s: 12`, `time_basis: "approximate-grass-12s"` and
  `outside_calibrated_domain: true`, as the engine reports for any schema 1
  model.
- A manifest with `model_version` but no valid `time_step_s` (a positive
  number) is served without any of the three fields. Show steps only. Nothing
  guesses a time.
- A field the manifest has in an invalid form is left out.

The three fields are omitted in every other state and when the manifest is
unavailable.

The existing optional `device` field keeps its manifest-based semantics: it is
omitted when the manifest is unavailable, including after output expiry. The
retained device summary feeds cluster statistics only; it does not change this
field's existing presence rules.

### `GET /v1/runs/{id}/result`

Available when `state` is `succeeded`. Example:

```json
{
  "id": "run_0123456789abcdef0123456789abcdef",
  "grid": {
    "rows": 512,
    "cols": 512,
    "cell_size_m": 30,
    "origin": { "lat": 41.97663, "lon": 24.58601 },
    "bounds": { "south": 41.83841, "west": 24.58601, "north": 41.98038, "east": 24.77607 }
  },
  "burn_probability_url": "/v1/runs/run_0123456789abcdef0123456789abcdef/burn_probability.tif",
  "manifest_url": "/v1/runs/run_0123456789abcdef0123456789abcdef/manifest",
  "arrival_time_url": "/v1/runs/run_0123456789abcdef0123456789abcdef/arrival_time.tif",
  "time_step_s": 6,
  "time_basis": "calibrated-0.4",
  "outside_calibrated_domain": false,
  "horizons": [
    {
      "minutes": 180,
      "file": "burn_probability_180min.tif",
      "url": "/v1/runs/run_0123456789abcdef0123456789abcdef/outputs/burn_probability_180min.tif"
    }
  ]
}
```

`time_step_s`, `time_basis` and `outside_calibrated_domain` follow the same
rules as in `GET /v1/runs/{id}`. `horizons` lists every horizon the request
asked for, in its order, with its minutes, file name and download URL. It is an
empty list for a run without horizons.

`grid.bounds` has the same read-only extent as the landscape listing. The
server derives origin and bounds from the landscape.

The response includes optional `arrival_time_url` only when an arrival-time
raster was stored. See [ADR-0024](decisions/ADR-0024-arrival-time-in-the-api.md).

Returns `409 run_not_ready` when the run has not succeeded, `404 run_not_found`
for an unknown or malformed ID, and `404 landscape_not_found` if the run's
landscape is no longer available.

### `GET /v1/runs/{id}/burn_probability.tif` and `GET /v1/runs/{id}/manifest`

Serve `burn_probability.tif` as `image/tiff` and `run_manifest.json` as
`application/json`. The service looks up stored outputs by run ID and fixed
file name. Both routes return `404 run_not_found` for an unknown or malformed
ID and `409 run_not_ready` when the run has not succeeded. A missing required
output on a succeeded run returns `503 service_unavailable`.

### `GET /v1/runs/{id}/arrival_time.tif`

Serves the optional `arrival_time_mean.tif` of a succeeded run as `image/tiff`.
The service looks it up by run ID and fixed file name.

The file is a float32 raster on the same grid as `burn_probability.tif`.
Each cell holds the mean simulation step when it ignited, averaged over the
ensemble members in which it burned. The ignition cell is `0`. A cell that
never burned holds `-1.0` (no data). Other values are nonnegative. Any time
displayed must be approximate and shown next to the simulation step.
See the [engine interface](engine-interface.md) and
[ADR-0023](decisions/ADR-0023-approximate-time-scale.md).

Returns `409 run_not_ready` when the run has not succeeded and
`404 run_not_found` when the run ID is unknown or malformed or when the run
has no arrival-time file. The other outputs remain available if only the
arrival-time file is absent.

### `GET /v1/runs/{id}/outputs/burn_probability_{minutes}min.tif`

Serves one horizon file of a succeeded run as `image/tiff`, for example
`/v1/runs/{id}/outputs/burn_probability_180min.tif` (ADR-0029 item 9). It is a
float32 raster on the same grid as `burn_probability.tif`: the fraction of
ensemble members in which the cell ignited at a step `t` with
`t × time_step_s ≤ minutes × 60`. Use these files, not the mean arrival time,
to say where the fire can be within a deadline.

Returns `404 run_not_found` for an unknown or malformed ID and for minutes the
run did not ask for in `horizons_min` (written as the engine writes them: no
leading zeros), `409 run_not_ready` when the run has not succeeded, and
`503 service_unavailable` when a requested file is not stored.

## Error codes (stable)

`invalid_request`, `ignition_outside_landscape`, `ignition_not_burnable`,
`limit_exceeded`, `landscape_not_found`, `run_not_found`, `run_not_ready`,
`rate_limited`, `engine_error`, `service_unavailable`.

Engine exits 2, 3 and 5 are reported as `engine_error`. Exit 4 is reported as
`limit_exceeded`. The engine's own error name (for example landscape_error for
exit 3) stays in the private engine log.
