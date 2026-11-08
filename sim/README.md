# sim: simulation engine

C++17 engine, CPU reference first (ADR-0008), CUDA second (ADR-0003).
Owner: Claude Code. Contract: `docs/engine-interface.md` (v1). Model: `docs/model/spread-model.md`.

Status: CPU reference engine implemented (T-001). CUDA is T-005.

## Build and test

Requirements: CMake 3.20+, a C++17 compiler (MSVC 2026, GCC 13+ or Clang 17+), and network
access on the first configure (dependencies are fetched and pinned by CMake `FetchContent`).

```
cmake -S sim -B sim/build -DCMAKE_BUILD_TYPE=Release
cmake --build sim/build --parallel
ctest --test-dir sim/build --output-on-failure
```

On Windows, run these from a "Developer PowerShell for VS 2026" (or after `vcvars64.bat`) so
MSVC is on `PATH`. The Ninja generator (`-G Ninja`) is the fastest option.

Dependencies (all GPL-3.0-compatible, pinned in `sim/CMakeLists.txt`):

| Library | Version | Licence | Use |
|---------|---------|---------|-----|
| nlohmann/json | 3.11.3 | MIT | request, landscape manifest and run manifest JSON |
| yaml-cpp | 0.9.0 | MIT | `config/spread_model.yaml` |
| GoogleTest | 1.15.2 | BSD-3-Clause | tests only |

GeoTIFF I/O is in-house (ADR-0012), no GDAL.

## Run

```
wildfire-sim run --config config/spread_model.yaml \
                 --request sim/tests/fixtures/request_small.json \
                 --landscape <landscape dir> \
                 --out <existing empty dir>
```

Optional flags:

| Flag | Default | Meaning |
|------|---------|---------|
| `--no-verify` | verify on | Skip the SHA-256 check of the rasters against `manifest.json` |
| `--max-ensemble N` | 2000 | Operator cap on `ensemble.size` |
| `--max-steps N` | 1000 | Operator cap on `max_steps` |
| `--max-cells N` | 4194304 (2048 × 2048) | Operator cap on landscape `rows × cols` |

`wildfire-sim --version` prints `{"engine_version": ..., "engine_commit": ...}`.

The 64 × 64 landscape `sim/tests/fixtures/landscape_small` arrives with T-004 (synthetic
landscape generator). Until then, the engine tests generate their landscapes in code
(`sim/tests/support/`).

## Exit codes

| Code | When | stdout `error` |
|------|------|----------------|
| 0 | Success | — |
| 2 | Request or config fails validation: unknown field, missing field, wrong type, value below the documented minimum or outside 0–30 m/s / 0–360°, ignition outside the grid or on a non-burnable cell. Also invalid invocation: unknown flag, missing flag, `--out` missing or not empty. | `invalid_request` |
| 3 | Landscape directory, `manifest.json`, `elevation.tif` or `fuel.tif` missing or unreadable; raster outside the ADR-0012 subset; size or pixel size not matching the manifest; checksum mismatch; non-finite elevation; fuel code not defined in the config | `landscape_error` |
| 4 | `ensemble.size` above `--max-ensemble`, `max_steps` above `--max-steps`, or grid above `--max-cells` | `limit_exceeded` |
| 5 | Any unexpected failure inside the engine, or failure to write outputs | `engine_error` |

The rule for 2 versus 4 (maintainer decision, 8 November 2026): values below the documented
minimum, wrong types and unknown fields are 2; values above an operator cap are 4.

## Output streams

- **stderr:** one JSON object per line, `{"level": ..., "event": ..., ...}`.
- **stdout:** exactly one JSON line at the end.
  - Success: `{"status":"succeeded","exit_code":0,"ensemble_completed":N,"runtime_ms":T}`
  - Failure: `{"status":"failed","exit_code":C,"error":"<code>","message":"<reason>"}`

## Files

- **Landscape `manifest.json`:** the engine reads `schema_version` (must be 1), `rows`,
  `cols`, `cell_size_m` and `checksums`, and ignores other fields. `checksums` maps file name to
  lowercase SHA-256 hex: `{"elevation.tif": "...", "fuel.tif": "..."}`.
- **`run_manifest.json`:** the fields in the contract. `config_sha256` is the SHA-256 of the
  config file bytes. `landscape_sha256` is the SHA-256 of the landscape's `manifest.json`
  bytes, which in turn pins both rasters. `engine_commit` is the git commit at configure time.
- **`burn_probability.tif`:** float32, one strip, with the georeferencing tags of
  `elevation.tif` copied unchanged, so it has the landscape's grid and CRS.

## Implementation notes

- The model formulae live only in `include/wildfire/model.hpp`, which the CUDA path will reuse.
- RNG: splitmix64 per member. `derive_seed(S, k) = mix64(S + (k + 1) · 0x9E3779B97F4A7C15)`.
  Uniform draws use the top 53 bits. The exact definition is in `model.hpp`.
- Draw order follows the spec: steps, burning cells in row-major order, neighbours
  N, NE, E, SE, S, SW, W, NW. One draw is made for every unburned in-grid neighbour, including
  non-burnable ones (p = 0), so the stream does not depend on fuel values.
- `tan(s)` is computed as rise / run, bounded to ±tan 60°. The spec's `tan(atan(x))` is
  mathematically the same, without two transcendental calls.
- A fuel class is burnable when `base_ignition > 0` and `burn_steps > 0`. The config loader
  rejects a class with `base_ignition > 0` and `burn_steps = 0`.
- Determinism: the CPU path is bit-reproducible for the same compiler, flags and platform.
  The build uses strict floating point (`/fp:precise`, `-ffp-contract=off`). It is tested by
  `sim/tests/determinism`.

## Performance (T-001 measurement)

`wildfire-bench <config> [runs] [size] [members] [speed_ms]` runs the full CLI pipeline (load,
validate, simulate, write) on a generated 512 × 512 synthetic landscape (sum of sines, 30 m cells),
ignition at the centre, `max_steps` 400, wind toward 225°.

Hardware: AMD Ryzen 7 260 (8 cores, 16 threads), 15 GB RAM, Windows 11, MSVC 14.51 Release.
The engine is single-threaded. Median of 5 runs, 500 members:

| Config | Wind | Median |
|--------|------|--------|
| `config/spread_model.yaml` as committed (`fuel_moisture_fraction` 0.10) | 6 m/s | 0.015 s |
| Same, with `fuel_moisture_fraction` 1.0 (stress case: fires spread widely) | 6 m/s | 18.3 s |
| Same, with `fuel_moisture_fraction` 1.0 | 15 m/s | 16.6 s |

Target: under 60 s. Met in both cases. With the committed config most fires burn out within a few
cells, which is why that run is so fast. The stress row shows the cost when fires spread.
