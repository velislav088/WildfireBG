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

The GTX 1660 (`sm_75`) was not reachable on 9 November. It was measured on 12 November; see
[Second GPU: GTX 1660](#second-gpu-gtx-1660-sm_75).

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


## Second GPU: GTX 1660 (`sm_75`)

The CUDA engine was built and run on a second, older GPU on 12 November 2026, with
`scripts/dev/gpu_check_sm75.sh` (T-042) at commit `9876ff7`. Everything in this section is copied
from the script's result file, `gpu-check-sm75-result.md`.

| Item | Value |
|------|-------|
| Machine | Homelab desktop, Linux |
| GPU, driver, memory | NVIDIA GeForce GTX 1660 (compute capability 7.5), driver 595.99.02, 6144 MiB |
| CUDA toolkit | 12.9 (V12.9.86), installed in a home directory without root |
| CPU | Intel Core i5-9400F at 2.90 GHz. The CPU engine is the single-threaded reference. |
| OS | Ubuntu 24.04, Linux 6.8.0-149-generic |
| C++ compiler | GNU 13.3.0, Release, `-ffp-contract=off` |
| CUDA flags | `--fmad=false`, no `--use_fast_math`, architecture `sm_75` only |

**GPU tests.** `ctest -L gpu`: 17 of 17 passed, none skipped, in 106.69 s. That includes
`Cuda.ScenarioKresnaTile` (the tile's rasters were copied from the laptop and match the checksums
in its manifest) and `Cuda.LargestAllowedRunFitsInDeviceMemory` on the 6 GB card.

**Equivalence.** The same five scenarios, seeds 11, 22 and 33, 500 members and 400 steps:

| Scenario | Max \|p_cpu − p_gpu\| | Cells differing (worst seed) | Burned cells (largest) |
|----------|-----------------------|------------------------------|------------------------|
| flat | **0** | 0 | 65,503 |
| wind | **0** | 0 | 48,770 |
| slope | **0** | 0 | 14,752 |
| mixed fuel | **0** | 0 | 48,221 |
| kresna tile | **0** | 0 | 59,165 |

Every scenario matches the CPU exactly, as on the RTX 5050, and the burned-cell counts are the same
as in the table above. The CPU side of this comparison was built with GCC on Linux, not with MSVC
on Windows.

**Speed.** Same run as in "Speed: CPU versus CUDA": 512 × 512 cells of 30 m, 500 members, 400
steps, seed 42, ignition at the centre, wind toward 225°, median of 5 runs of the full CLI pipeline.

| Landscape | Wind | CPU, one thread (i5-9400F) | CUDA (GTX 1660) | Speed-up |
|-----------|------|----------------------------|-----------------|----------|
| generated (sum of sines) | 6 m/s | 7.73 s | 0.394 s | **19.6×** |
| generated (sum of sines) | 0 m/s | 5.74 s | 0.296 s | **19.4×** |
| `synthetic-01` (T-004) | 6 m/s | 8.57 s | 0.431 s | **19.9×** |
| `synthetic-01` (T-004) | 0 m/s | 3.44 s | 0.200 s | **17.2×** |

How to read this beside the laptop's table:

- The speed-up is larger here because this machine's CPU thread is slower, not because the GTX 1660
  is the faster card. Do not compare the two speed-up columns.
- The two CUDA columns are not a like-for-like comparison either. The laptop was measured on
  9 November, before the engine recorded arrival times, with another compiler, operating system
  and toolkit version. Recording arrival times raised the laptop CUDA medians by 6.3 to 8.4 %;
  those later medians are in the T-051 table below.
- What the two tables do show together: the same code runs on both architectures, gives the same
  maps as the CPU on both, and meets the 5× target on both.

A first run of the script the same day, before the Kresna rasters were copied, skipped the Kresna
scenario and gave the same result for everything else (speed-ups 19.6×, 19.3×, 19.7× and 17.1×).

## T-051 arrival recording cost (10 November 2026)

The old binary was built before source edits at `7ece3ef` (accepted ADR contract, no arrival
implementation); the new binary records arrivals and writes the extra TIFF. Same Ryzen 7
260 laptop, Windows 11, MSVC 19.51.36260.0 Release `/fp:precise`, engine 0.2.0 and unchanged
model 0.2-provisional. Each row is 512 x 512, 30 m cells, 500 members, 400 steps, seed 42,
ignition at centre, wind toward 225 degrees, median of five full CLI runs. The old and new
row pairs below ran serially, without concurrent benchmark jobs or builds. Earlier overlapping
samples were discarded. Timing noise remains visible; a lower new median is not evidence
that arrival recording accelerates simulation.

| Landscape | Wind | Before, CPU | With arrivals, CPU |
|-----------|------|-------------|--------------------|
| generated (sum of sines) | 6 m/s | 8.64661 s | 8.25610 s |
| generated (sum of sines) | 0 m/s | 6.07174 s | 6.11855 s |
| synthetic-01 (seed 7) | 6 m/s | 9.48564 s | 9.41894 s |
| synthetic-01 (seed 7) | 0 m/s | 4.03246 s | 4.14756 s |

The five old generated/wind6 samples were 9.19007, 9.22262, 8.47208, 6.72613 and 8.64661 s;
the new samples were 8.51912, 8.33780, 8.25000, 8.25610 and 8.22398 s. The old generated/wind0
samples were 6.10041, 6.07174, 6.10810, 6.03298 and 6.04018 s; the new samples were 6.08665,
6.14054, 6.11976, 6.08350 and 6.11855 s.

Reproduce each row with separate old and new build trees (do not rebuild the old tree from
new source). Both binaries read only schema 1 configs, and the rows were measured on model
0.2-provisional, so give them that file from the commit the old binary was built at:

```powershell
git show 7ece3ef:config/spread_model.yaml > spread_model-0.2.yaml
# Repeat for wind 6 and 0. Omit landscape_dir for the generated landscape.
<old-build>/wildfire-bench.exe spread_model-0.2.yaml 5 512 500 6 cpu [landscape_dir]
<new-build>/wildfire-bench.exe spread_model-0.2.yaml 5 512 500 6 cpu [landscape_dir]
```

Generate synthetic-01 with `python scripts/data/make_synthetic_landscape.py --seed 7 --size 512
--out <landscape_dir>`. Python needs numpy (the local run used numpy 2.5.4).

### Completed CUDA hardware validation (10 November 2026)

The maintainer connected laptop power and authorized the deferred hardware checks. The new
Release CUDA build at implementation revision `5e00c44c441795990ff5d84195b649433c3b037c`
passed the full serial suite: **85/85 CTest tests, no skips**, including all 17 `gpu`-labelled
tests (71.48 s total; 68.09 s labelled GPU time). Hardware and compiler match the environment
table above. The old CUDA binary was built separately from an explicit `git archive` ZIP of
`7ece3efbb9d972b700efd7e9b6c2b2bc70fe2a97`, with the same Release toolchain, pinned dependencies,
`--fmad=false`, `sm_75` and `sm_120`.

Same-device old/new CUDA replay of `request_small.json` produced byte-identical probability
TIFFs. Both SHA256 values are
`265682ee80e17653fa44da5f93b5e034fb1b847970c2a87adb04da96fb33ebf9`.
This is an independent pre-arrival CUDA baseline, rather than a CPU/CUDA agreement substitute.

All 27 existing CPU/CUDA comparison cases passed the arrival bound of **1e-3 simulation
steps** on equal-count burned cells. Every case excluded **zero** cells for mismatched burn
counts; never-burned cells were checked separately for -1 means and zero sums. The tests
assert the per-cell bound; they do not print an observed maximum arrival difference.
Every probability comparison had maximum absolute difference 0. The following counts are
from the complete CTest run; tuples follow the seed order shown.

| Landscape/scenario | Seeds | Wind (m/s) | Compared burned cells | Never-burned cells |
|--------------------|-------|------------|-----------------------|--------------------|
| landscape_small, 64 x 64 | 42, 7, 2026 | 0 | 3791, 3786, 3787 | 305, 310, 309 |
| landscape_small, 64 x 64 | 42, 7, 2026 | 6 | 3779, 3780, 3777 | 317, 316, 319 |
| synthetic-01, 512 x 512 | 42, 7, 2026 | 0 | 91299, 93568, 94856 | 170845, 168576, 167288 |
| synthetic-01, 512 x 512 | 42, 7, 2026 | 6 | 97293, 94128, 98103 | 164851, 168016, 164041 |
| flat, 256 x 256 | 11, 22, 33 | 0 | 65469, 65503, 65370 | 67, 33, 166 |
| wind, 256 x 256 | 11, 22, 33 | 12 | 48662, 48770, 48084 | 16874, 16766, 17452 |
| slope, 256 x 256 | 11, 22, 33 | 0 | 14752, 14097, 13764 | 50784, 51439, 51772 |
| mixed fuel, 256 x 256 | 11, 22, 33 | 6 | 47608, 47527, 48221 | 17928, 18009, 17315 |
| Kresna, 512 x 512 | 11, 22, 33 | 6 | 58210, 59165, 58392 | 203934, 202979, 203752 |

The Kresna TIFFs were copied from an existing local worktree only after matching the tracked
manifest: elevation SHA256
`82c8ee27b0ea6d4d9ef1c1026a473a919f80aa3847e97e225d4cb7acb0a39c9d`;
fuel SHA256 `baa7ea0070690d206d7bdf7eaab025602e3ef39835b4cebd5e5dd9af6823ddba`.
No manifest or tracked input was changed. Exact first-claim/cutoff arrival timing, arrival TIFF
byte determinism, manifest output names and batch-size invariance also passed on the GPU.

CUDA adds one uint32 step per member/cell plus one uint64 aggregate per landscape cell.
Batch sizing accounts for both: the aggregate is allocated before querying free memory;
per-member storage increases from 12 to 16 bytes per cell, plus the two frontier counts.
The new `Cuda.LargestAllowedRunFitsInDeviceMemory` completed 2048 x 2048 cells / 2000 members
in **23 batches**, compared with the historical pre-arrival 18-batch observation above. Batch
counts depend on free device memory at execution time.

The benchmark harness was re-run for both CUDA builds with all four cases, median of five
full CLI runs, 512 x 512 cells / 500 members / 400 steps / seed 42, centre ignition and wind
toward 225 degrees. Each build ran serially, without overlapping builds or engine workloads;
the old run completed before the new run began. The new pipeline also writes the arrival TIFF.

| Landscape | Wind | Before, CPU | With arrivals, CPU | Before, CUDA | With arrivals, CUDA | CUDA change |
|-----------|------|-------------|--------------------|--------------|---------------------|-------------|
| generated (sum of sines) | 6 m/s | 8.132170 s | 4.050650 s | 0.349559 s | 0.378766 s | 8.4% |
| generated (sum of sines) | 0 m/s | 3.038100 s | 2.999870 s | 0.276093 s | 0.298261 s | 8.0% |
| synthetic-01 (seed 7) | 6 m/s | 4.627540 s | 4.896270 s | 0.382958 s | 0.407210 s | 6.3% |
| synthetic-01 (seed 7) | 0 m/s | 1.811550 s | 1.886840 s | 0.212216 s | 0.229221 s | 8.0% |

CUDA full-pipeline medians increased by 6.3-8.4% in this session. CPU timing
variability is visible, especially in the old generated/wind6 samples (5.05413, 8.45232,
8.13217, 8.19044, 7.71390 s); the apparent CPU decrease in that row is not an arrival benefit.
The earlier CPU-only session above remains a separate observation. These medians are measured
end-to-end costs, including device initialization and I/O, rather than isolated kernel overhead.
Both benchmark harness runs also executed all five equivalence scenarios without skips.


The raw CTest, baseline, build and benchmark logs remain ignored under
`sim/build-arrival-cuda/T051-*`; the committed checkpoint records their paths and reproduction.
