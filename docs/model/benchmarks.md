# Benchmarks and CPU–CUDA equivalence

The record of how fast the CUDA engine is and how closely it matches the CPU reference. The report
(T-022) copies these numbers unchanged. Task T-010 (Linear WIL-35).

Reproduce everything below with one command, from a CUDA build of the engine (see `sim/README.md`):

```
python sim/bench/run_benchmarks.py --build sim/build-cuda
```

The Kresna scenario also needs the real tile:
`python scripts/data/make_bulgaria_landscape.py --tile kresna --out data/landscapes/kresna`.

## Environment

| Item | Value |
|------|-------|
| Machine | Gigabyte A16 laptop |
| GPU, driver, memory | NVIDIA GeForce RTX 5050 Laptop GPU (compute capability 12.0), driver 621.14, 8151 MiB |
| CUDA toolkit | 13.5 (V13.5.37) |
| CPU | AMD Ryzen 7 260 (8 cores, 16 threads). The CPU engine is the single-threaded reference. |
| OS | Windows 11 (10.0.26300) |
| C++ compiler | MSVC 19.51.36260.0 (Visual Studio 2026), Release, `/fp:precise` |
| CUDA flags | `--fmad=false`, no `--use_fast_math`, architectures `sm_75` and `sm_120` (the run uses `sm_120`) |
| Engine and model | engine 0.2.0, model 0.2-provisional (`config/spread_model.yaml`), counter-based draws (ADR-0013) |

## Speed: CPU versus CUDA

512 × 512 cells of 30 m, 500 members, 400 steps, seed 42, ignition at the centre, wind toward
225°. Each time is the **median of 5 runs of the full CLI pipeline** (load and validate inputs,
simulate, write `burn_probability.tif` and `run_manifest.json`), so it includes file I/O and, for
CUDA, device set-up. Measured 9 November 2026.

| Landscape | Wind | CPU, one thread | CUDA (RTX 5050) | Speed-up |
|-----------|------|-----------------|-----------------|----------|
| generated (sum of sines, `wildfire-bench` default) | 6 m/s | 4.61 s | 0.347 s | **13.3×** |
| generated (sum of sines) | 0 m/s | 3.30 s | 0.276 s | **11.9×** |
| `synthetic-01` (T-004, seed 7) | 6 m/s | 5.15 s | 0.383 s | **13.4×** |
| `synthetic-01` (T-004, seed 7) | 0 m/s | 2.01 s | 0.205 s | **9.8×** |

Target: 5× or more. Met in every case.

An earlier independent run on the same day (T-005, PR #33) measured 4.69 s / 0.360 s (13.0×),
3.31 s / 0.268 s (12.4×), 5.14 s / 0.381 s (13.5×) and 2.10 s / 0.193 s (10.8×) for the same four
rows. The two runs agree within about 5 %. CPU times on this laptop vary by up to about 20 % between
sessions, depending on power and thermal state.

Not measured:

- **CPU multi-threaded.** The CPU engine is the single-threaded reference by design (ADR-0008). A
  multi-threaded CPU engine is not part of the project, so there is no such row.
- **GTX 1660 desktop (`sm_75`).** The `sm_75` code is built and present in the binary
  (`cuobjdump --list-elf`), but it has not been run: the desktop was not reachable.

## Equivalence: CPU versus CUDA

Tolerance: `|p_cpu − p_gpu| ≤ 0.01` in every cell (`docs/model/spread-model.md`). Each scenario
runs seeds 11, 22 and 33, with 500 members and 400 steps, and compares the CPU and CUDA
`burn_probability` cell by cell. Tests `Cuda.Scenario*` in `sim/tests/gpu/test_cuda_engine.cpp`.

| Scenario | What it stresses | Grid | Max \|p_cpu − p_gpu\| | Cells differing (worst seed) | Burned cells (largest) |
|----------|------------------|------|-----------------------|------------------------------|------------------------|
| flat | Fuel and draws only: uniform grass, flat, calm | 256 × 256 | **0** | 0 | 65,503 |
| wind | Wind factor: uniform grass, flat, 12 m/s toward east | 256 × 256 | **0** | 0 | 48,770 |
| slope | Slope factor up and down: grass on a north–south ridge (0.5 m/m flanks), calm | 256 × 256 | **0** | 0 | 14,752 |
| mixed fuel | All five fuel classes, flat, 6 m/s toward north-east | 256 × 256 | **0** | 0 | 48,221 |
| kresna tile | Real DEM and land cover (T-008), 6 m/s toward north-east | 512 × 512 | **0** | 0 | 59,165 |

Every scenario matches exactly. That is expected. Both engines draw identical random numbers
(ADR-0013), use the same host-computed wind, distance and fuel tables, and compute the slope factor
with the same `model.hpp` function, built without fused multiply-add on the GPU. A cell could
differ only if `exp` rounded differently on the two devices for a draw lying within one rounding
error of its probability, and none did here.

The test can fail. A deliberate 5 % change to the GPU wind factor made the equivalence test fail with
differences of 0.16 to 0.23 (T-005, PR #33).

Earlier equivalence runs (T-005): seeds 42, 7 and 2026, wind 0 and 6 m/s, on `landscape_small`
(64 × 64) and `synthetic-01` (512 × 512). Maximum difference 0 in all 12 runs.

## Memory

Members are processed in batches sized from free device memory. 2048 × 2048 cells with 2000 members
(the largest run the CLI allows by default) completes in 18 batches on the 8 GB card
(`Cuda.LargestAllowedRunFitsInDeviceMemory`).
