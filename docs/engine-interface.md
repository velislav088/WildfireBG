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
| `arrival_time_mean.tif` | float32 raster, same grid as the landscape. Mean step at which the cell ignited, over the members in which it burned. Unit: simulation steps. A step has no calibrated duration; the web app may show an approximate time next to
the step under ADR-0023. The ignition cell is `0`. A cell that burned in no member holds `-1.0`. Optional for consumers: they may ignore it. Added by ADR-0021. |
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
