# Engine interface (contract v1)

This document defines how the API drives the simulation engine. The engine is a
command-line program. The API never imports engine code. Changing this contract needs
an ADR and maintainer approval (`CODEOWNERS`).

- **Contract version:** `schema_version: 1`
- **Engine versions** use Semantic Versioning and are reported in every manifest.

## Invocation

```
wildfire-sim run \
  --config   <path to spread_model.yaml> \
  --request  <path to request.json> \
  --landscape <path to landscape directory> \
  --out      <empty output directory> \
  [--device  cpu|cuda]
```

- `--device` is optional and defaults to `cpu`, the reference engine. `cuda` runs the CUDA engine,
  which matches the CPU result within the tolerance in `docs/model/spread-model.md`. Any other value
  is exit 2. If CUDA is unavailable (an engine built without CUDA, no CUDA device, or a CUDA runtime
  failure), the run fails with exit 5 and `error` `engine_error`, with a message starting `cuda:`.
  `run_manifest.json` records the device actually used: `cpu` or `cuda:<device name>`.
  (Optional flag added in T-005, pre-approved by the maintainer as a minor change.)
- `--out` must exist and be empty. The engine refuses to overwrite existing output.
- The engine writes only inside `--out`. It never writes elsewhere.
- Logs go to stderr as one JSON object per line. Stdout is reserved for a final JSON
  summary line.

## Exit codes

| Code | Meaning | API maps to |
|------|---------|-------------|
| 0 | Success | `succeeded` |
| 2 | Invalid request or config (validation failed) | `failed`, code `invalid_request` |
| 3 | Landscape missing or inconsistent with its manifest | `failed`, code `landscape_error` |
| 4 | Limit exceeded (grid, ensemble, steps) | `failed`, code `limit_exceeded` |
| 5 | Internal error (bug or device failure) | `failed`, code `engine_error` |

## Request file (`request.json`)

```json
{
  "schema_version": 1,
  "ignition": { "row": 240, "col": 310 },
  "wind": { "speed_ms": 6.0, "toward_deg": 225.0 },
  "ensemble": { "size": 500, "seed": 42 },
  "max_steps": 400
}
```

| Field | Type | Rules |
|-------|------|-------|
| `ignition.row`, `ignition.col` | integer | Inside the landscape grid; the cell must be burnable |
| `wind.speed_ms` | number | 0 to 30 m/s |
| `wind.toward_deg` | number | 0 to 360, degrees clockwise from north, the direction the wind blows toward |
| `ensemble.size` | integer | 1 to 2000 (MVP cap; configurable by the operator) |
| `ensemble.seed` | unsigned 64-bit integer | Any value; same seed means identical output |
| `max_steps` | integer | 1 to 1000 (schema 2: up to 50,000, see "Contract v2 additions") |

Unknown fields are rejected (exit 2). This keeps the contract strict.

## Landscape directory

```
<landscape>/
  manifest.json     # schema_version, name, crs, cell_size_m, rows, cols, sources, checksums
  elevation.tif     # float32, metres, same grid as fuel
  fuel.tif          # uint8, fuel class codes (see config/spread_model.yaml)
```

- Grid is a regular raster. `cell_size_m` is the same in both directions.
- The engine verifies checksums in `manifest.json` when `--verify` is passed (on by default).

## Outputs (in `--out`)

| File | Content |
|------|---------|
| `burn_probability.tif` | float32 raster, same grid as the landscape. Value in [0, 1]: fraction of ensemble members in which the cell burned. |
| `arrival_time_mean.tif` | float32 raster, same grid as the landscape. Mean step at which the cell ignited, over the members in which it burned. Unit: simulation steps. A step has no calibrated duration; the web app may show an approximate time next to the step under ADR-0023. The ignition cell is `0`. A cell that burned in no member holds `-1.0`. Optional for consumers: they may ignore it. Added by ADR-0021. |
| `run_manifest.json` | Everything needed to reproduce the run: engine version, git commit, config checksum, landscape checksum, request echo, timing, device used (`cpu` or `cuda:<name>`) |

`run_manifest.json` example:

```json
{
  "schema_version": 1,
  "engine_version": "0.1.0",
  "engine_commit": "3f2a1c9",
  "device": "cpu",
  "config_sha256": "…",
  "landscape_sha256": "…",
  "request": { "...": "echo of request.json" },
  "ensemble_completed": 500,
  "outputs": ["burn_probability.tif", "arrival_time_mean.tif"],
  "runtime_ms": 1820,
  "started_at": "2026-11-08T18:00:00Z"
}
```

## Determinism guarantee

For the CPU engine, the same engine version, config, landscape, request and seed
produce a byte-identical `burn_probability.tif`. This is a tested property
(`sim/tests/determinism`). The CUDA engine must match the CPU output within the tolerance
in `docs/model/spread-model.md`.

The arrival-time raster and the `outputs` manifest list are additive (ADR-0021). `burn_probability.tif`
is byte-identical to what earlier engines wrote for the same request. The arrival raster is
deterministic on one device, and CPU and CUDA agree on it within `1e-3` steps in cells where their
burn counts agree.

## Contract v2 additions (ADR-0029, engine 0.3.0)

These are additive. Version 1 configs and requests are read exactly as before and give
byte-identical rasters.

### Config schema 2

`schema_version: 2` replaces `time_step_s` with `step_s_per_m`, moves `wind_coefficient` and
`slope_coefficient` into each fuel class, and adds `time_basis` and `calibrated_domain`:

```yaml
schema_version: 2
model_version: "0.4-calibrated"
time_basis: calibrated-0.4
step_s_per_m: 0.2              # a run's step is step_s_per_m * cell_size_m seconds
neighborhood: moore8
max_ignition_probability: 0.95
fuel_moisture_fraction: 1.0
calibrated_domain:
  wind_speed_ms: { min: 2, max: 12 }
  cell_sizes_m: [30, 60]
fuel_classes:
  1: { name: grass, base_ignition: 0.45, burn_steps: 3, wind_coefficient: 0.11, slope_coefficient: 1.5 }
```

The values above illustrate the shape; the calibrated ones come with model `0.4-calibrated`. A top-level
`wind_coefficient`, `slope_coefficient` or `time_step_s` in schema 2 is an unknown key (exit 2).
The slope coefficient moved into each class with amendment 2 of ADR-0029 (December 2026), before
any schema 2 config was deployed.

### Request schema 2

`schema_version: 2` allows everything in version 1, plus:

| Field | Type | Rules |
|-------|------|-------|
| `max_steps` | integer | 1 to 50,000 (schema maximum, exit 2 above it); the operator cap `--max-steps` (default 1,000) still applies (exit 4) |
| `horizons_min` | array of integers, optional | 1 to 6 values, each at least 1, strictly increasing, and each within the run: `minutes × 60 ≤ max_steps × time_step_s` (exit 2 otherwise) |
| `wind_series` | array of objects | Wind that changes over time, instead of `wind`; see "Wind series" below |

A version 1 request with `max_steps` above 1,000 is exit 2 when the operator cap allows it, and exit
4 as before when it does not.

#### Wind series

The request accepts either `wind`, as today, or `wind_series`, never both (ADR-0029, items 14 and 15):

```json
"wind_series": [
  { "from_min": 0,   "speed_ms": 6.0, "toward_deg": 225.0 },
  { "from_min": 120, "speed_ms": 9.0, "toward_deg": 90.0 }
]
```

| Field | Type | Rules |
|-------|------|-------|
| `wind_series` | array | 1 to 168 entries, which is hourly for a week |
| `wind_series[].from_min` | integer | Minutes after ignition. The first entry has `from_min` 0, the values strictly increase, and every value is less than the run's length in minutes: `from_min × 60 < max_steps × time_step_s` |
| `wind_series[].speed_ms` | number | As `wind.speed_ms`: 0 to 30 m/s |
| `wind_series[].toward_deg` | number | As `wind.toward_deg`: 0 to 360 |

- Each entry holds until the next one. At step `t`, the entry that applies is the last one whose
  `from_min × 60 ≤ (t − 1) × time_step_s`. So a step uses the wind at its start, and an entry that
  starts inside a step applies from the next step.
- Both `wind` and `wind_series`, neither of them, a malformed series, or an entry at or after the
  run's end is exit 2. In a version 1 request, `wind_series` is an unknown field (exit 2). The check
  against the run's length uses the run's `time_step_s`, so it happens after the landscape loads.
- A series with one entry gives the same `burn_probability.tif`, `arrival_time_mean.tif` and horizon
  rasters, byte for byte on the same device, as the same `wind` object. The manifest differs, because
  it echoes the request.

### Outputs and manifest

- For each horizon, `burn_probability_<minutes>min.tif`: float32, the landscape grid, the fraction of
  members in which the cell ignited by the last step within the horizon (`docs/model/spread-model.md`,
  "Output").
- `run_manifest.json` gains, for every run:

  | Field | Meaning |
  |-------|---------|
  | `model_version` | The config's model version |
  | `time_step_s` | Seconds per step for this run: `time_step_s` of a schema 1 config, `step_s_per_m × cell_size_m` for schema 2 |
  | `time_basis` | What the time is based on: `approximate-grass-12s` for schema 1 (ADR-0023), the config's `time_basis` for schema 2 |
  | `outside_calibrated_domain` | `true` when the wind, or any entry of its wind series, is outside `calibrated_domain.wind_speed_ms`, or the cell size is not in `cell_sizes_m`; always `true` for schema 1 |
  | `horizons` | Only when horizons were requested: `[{"minutes": 180, "file": "burn_probability_180min.tif"}, ...]` |

  `outputs` lists every file written, horizon files included. The manifest's `schema_version` stays 1:
  the new fields are additive.

## Compatibility rules

- Adding an optional field to a request or manifest is a minor change, and the engine
  ignores unknown fields only in manifests, never in requests.
- Removing or renaming a field, changing an exit code, or changing a unit is a major
  change and needs an ADR.

## Clarifications to v1 (accepted 8 November 2026)

These fill gaps found while implementing the CPU engine (T-001). They do not change any field,
unit or exit code.

1. The landscape `manifest.json` field `checksums` is an object:
   `{"elevation.tif": "<sha256 hex>", "fuel.tif": "<sha256 hex>"}`.
2. In `run_manifest.json`, `landscape_sha256` is the SHA-256 of the landscape's `manifest.json` bytes
   (which pin both rasters), and `config_sha256` is the SHA-256 of the config file bytes.
3. An invalid invocation (unknown flag, `--out` missing or not empty) is exit 2.
4. Exit 2 is for a wrong type, an unknown field, or a value below its minimum. Exit 4 is for a value
   above an operator cap. The caps are the CLI flags `--max-ensemble` (default 2000), `--max-steps`
   (default 1000) and `--max-cells` (default 2048 x 2048). `--no-verify` turns off checksum verification.
5. On stdout the engine prints one JSON summary line, `{"status", "exit_code", ...}`, with `error` set on
   failure. The process exit code is authoritative. The format is documented in `sim/README.md`.
6. Random draws follow ADR-0013 (counter-based). A draw is not made for neighbours that cannot ignite.
