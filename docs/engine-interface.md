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
  --out      <empty output directory>
```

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
| `max_steps` | integer | 1 to 1000 |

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
  "runtime_ms": 1820,
  "started_at": "2026-11-08T18:00:00Z"
}
```

## Determinism guarantee

For the CPU engine, the same engine version, config, landscape, request and seed
produce a byte-identical `burn_probability.tif`. This is a tested property
(`sim/tests/determinism`). The CUDA engine must match the CPU output within the tolerance
in `docs/model/spread-model.md`.

## Compatibility rules

- Adding an optional field to a request or manifest is a minor change, and the engine
  ignores unknown fields only in manifests, never in requests.
- Removing or renaming a field, changing an exit code, or changing a unit is a major
  change and needs an ADR.
