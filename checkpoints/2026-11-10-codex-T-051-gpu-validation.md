# Checkpoint: 2026-11-10, codex, T-051 GPU validation

- **Agent:** codex
- **Sprint:** 1
- **Branch:** `feat/T-051-arrival-time-output`
- **PR:** #120 (implementation; #115 accepted the contract)
- **Implementation revision tested:** `5e00c44c441795990ff5d84195b649433c3b037c`

## Done this session

- Finished the deferred GPU validation after the maintainer connected laptop power and explicitly
  requested completion. This continues the targeted engine-lane takeover; no source code changed.
- Full Release CUDA CTest: **85/85 passed, no skips**, including all 17 GPU-labelled tests,
  all five scenarios including the real Kresna tile, arrival timing/cutoff, arrival TIFF byte
  determinism, manifest output names, batch-size invariance and absent-device error mapping.
  Runtime: 71.48 s total; 68.09 s labelled GPU time.
- All 27 CPU/CUDA comparison cases pass the per-cell arrival tolerance of 1e-3 simulation steps.
  No cells are excluded for unequal burn counts; never-burned cells are checked separately.
  Comparisons cover spread beyond ignition. The test asserts the bound and does not print an
  observed maximum arrival difference. All probability comparisons have maximum difference 0.
  Complete per-seed compared/never-burned counts are in `docs/model/benchmarks.md`.
- Built old pre-arrival CUDA separately from pinned revision
  `7ece3efbb9d972b700efd7e9b6c2b2bc70fe2a97` using an explicit git archive ZIP, not a binary
  PowerShell pipe. The old engine source was never rebuilt from new source.
- Same-device old/new CUDA probability bytes match. Both TIFF SHA256 values:
  `265682ee80e17653fa44da5f93b5e034fb1b847970c2a87adb04da96fb33ebf9`.
- Re-ran the documented benchmark harness on both CUDA builds, with all four landscape/wind
  cases and five samples per CPU/CUDA median. Both runs also executed all five equivalence
  scenarios without skips. Runs were serial: old completed before new started, with no parallel
  engine workloads or builds. Raw subprocess output preserves every timing sample.
- Largest allowed 2048 x 2048 / 2000-member GPU run completes in **23 batches** with arrivals.
  Historical pre-arrival observation was 18; free memory affects this count.
- Recovered only ignored Kresna elevation/fuel TIFFs from
  `C:/Users/Gigabyte/Projects/WildfireBG-claude/data/landscapes/kresna`, verifying each against
  the tracked manifest before copying. Neither manifest nor tracked input changed.

## Decisions made or changed

None. ADR-0021 was already approved. No source fixes, tolerance changes or excluded scenarios.

## Contracts touched

None. Engine/API contracts and model configuration are unchanged.

## Tests and checks

Environment: Gigabyte A16, Ryzen 7 260 (single-threaded CPU reference), Windows 11
10.0.26300; NVIDIA RTX 5050 Laptop GPU, 8151 MiB, driver 621.14; CUDA toolkit 13.5.37;
MSVC 19.51.36260.0 Release `/fp:precise`; CUDA `--fmad=false`, `sm_75` and `sm_120`.

Commands from `C:/Users/Gigabyte/Projects/WildfireBG-pr-review`:

```powershell
ctest --test-dir sim/build-arrival-cuda --output-on-failure -V -j 1
git archive --format=zip --output=sim/build-arrival-cuda/T051-old-source.zip 7ece3efbb9d972b700efd7e9b6c2b2bc70fe2a97
Expand-Archive -LiteralPath sim/build-arrival-cuda/T051-old-source.zip -DestinationPath sim/build-arrival-old-source
# Inside the VS x64 developer environment:
cmake -S sim/build-arrival-old-source/sim -B sim/build-arrival-before-cuda -G Ninja -DCMAKE_BUILD_TYPE=Release -DWILDFIRE_ENABLE_CUDA=ON -DPython3_EXECUTABLE=C:/Users/Gigabyte/Projects/WildfireBG/api/.venv/Scripts/python.exe -DFETCHCONTENT_SOURCE_DIR_NLOHMANN_JSON=C:/Users/Gigabyte/Projects/WildfireBG-pr-review/sim/build-arrival-before/_deps/nlohmann_json-src -DFETCHCONTENT_SOURCE_DIR_YAML_CPP=C:/Users/Gigabyte/Projects/WildfireBG-pr-review/sim/build-arrival-before/_deps/yaml_cpp-src -DFETCHCONTENT_SOURCE_DIR_GOOGLETEST=C:/Users/Gigabyte/Projects/WildfireBG-pr-review/sim/build-arrival-before/_deps/googletest-src
cmake --build sim/build-arrival-before-cuda --parallel 8
python sim/tests/compare_probability_baseline.py --old-engine sim/build-arrival-before-cuda/wildfire-sim.exe --new-engine sim/build-arrival-cuda/wildfire-sim.exe --device cuda
python scripts/data/make_synthetic_landscape.py --seed 7 --size 512 --out sim/build-arrival-before-cuda/tests/synthetic-01
python sim/bench/run_benchmarks.py --build sim/build-arrival-before-cuda --out sim/build-arrival-cuda/T051-before-bench.md
python sim/bench/run_benchmarks.py --build sim/build-arrival-cuda --out sim/build-arrival-cuda/T051-after-bench.md
git diff --check
```

Python was `C:/Users/Gigabyte/Projects/WildfireBG/api/.venv/Scripts/python.exe`, with numpy
2.5.4 / rasterio 1.5.2. VS developer environment:
`C:/Program Files/Microsoft Visual Studio/18/Community/Common7/Tools/VsDevCmd.bat -arch=x64`.
The benchmark commands above were executed through the ignored `T051-log-bench.py` wrapper,
which loads the unchanged harness and logs every successful subprocess stdout before returning
it unchanged to the harness; no parameters or calculations are altered. Old source Kresna
TIFFs were supplied before its scenarios ran. New synthetic fixture was generated by CTest.

Every benchmark row uses 512 x 512 / 30 m cells, 500 members, 400 steps, seed 42, centre
ignition, wind toward 225 degrees, median of five full CLI pipelines including output I/O.

| Landscape | Wind | Old CPU (s) | New CPU (s) | Old CUDA (s) | New CUDA (s) |
|-----------|------|-------------|-------------|--------------|--------------|
| generated | 6 m/s | 8.132170 | 4.050650 | 0.349559 | 0.378766 |
| generated | 0 m/s | 3.038100 | 2.999870 | 0.276093 | 0.298261 |
| synthetic-01 | 6 m/s | 4.627540 | 4.896270 | 0.382958 | 0.407210 |
| synthetic-01 | 0 m/s | 1.811550 | 1.886840 | 0.212216 | 0.229221 |

CUDA medians increased 6.3-8.4%. CPU timing variability is visible; the large CPU
reduction in the first row is not evidence of an arrival speed improvement. These are
full-pipeline measurements, not isolated kernel costs.

Ignored evidence retained in `sim/build-arrival-cuda/`:

- `T051-full-ctest.log`: complete verbose suite, all 27 arrival diagnostics and batching.
- `T051-old-source.zip`, `T051-old-cuda-build.log`: old pinned source/build provenance.
- `T051-cuda-baseline.log`: exact old/new CUDA hashes.
- `T051-before-bench-raw.log`, `T051-after-bench-raw.log`: commands, individual samples,
  exact medians, all scenario output and new arrival coverage.
- `T051-before-bench.md`, `T051-after-bench.md`: harness environment and result tables.
- `T051-before-bench.log`, `T051-after-bench.log`: harness execution output.

Kresna elevation SHA256: `82c8ee27b0ea6d4d9ef1c1026a473a919f80aa3847e97e225d4cb7acb0a39c9d`;
fuel: `baa7ea0070690d206d7bdf7eaab025602e3ef39835b4cebd5e5dd9af6823ddba`.
Synthetic-01 elevation SHA256: `52bec8881f5713b757bb8f388f636eb2f78b4a0ff721de684d293dd048eb5c58`;
fuel: `0535d16ffce6c2ba9acf476cb594a544c23c6847e5b82b411fdb28cedee98106`.

## Blockers and open questions

Local hardware gates are satisfied. PR review and fresh CI remain the parent session's
responsibility; this validation does not claim merged-main CI or close the Linear issue.
No push, merge, branch switch or Linear changes were performed in this delegated task.

## Proposals outside scope

None.

## Next three actions

1. [codex] WIL-89 T-051: independently review this evidence, update brief/plan/PR and run fresh CI.
2. [maintainer/codex] WIL-89 T-051: merge only when review and required CI gates are satisfied;
   confirm the GPU job on main before final completion.
3. [codex] T-052: consume the existing small fixture and approved arrival output semantics
   in its separate API implementation.
