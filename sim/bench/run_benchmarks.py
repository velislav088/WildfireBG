#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Reproduce the CPU-versus-CUDA benchmark and equivalence tables (T-010) with one command.

  python sim/bench/run_benchmarks.py --build sim/build-cuda [--out bench-results.md]

Needs a CUDA build of the engine (-DWILDFIRE_ENABLE_CUDA=ON) with its tests built. Standard library
only. It:
  1. records the environment: GPU, driver, CUDA toolkit, CPU, compilers, CUDA flags and architectures;
  2. times the full CLI pipeline with wildfire-bench: 512 x 512 cells, 500 members, 400 steps, median
     of 5 runs, CPU engine (one thread) and CUDA engine, wind 6 and 0 m/s, on the generated
     landscape and on synthetic-01 (when the build tree has it, from the gpu CTest fixture);
  3. runs the equivalence scenarios (Cuda.Scenario*, on model 0.3 in config/spread_model-0.3.yaml)
     and the live model's equivalence test (Cuda.CalibratedConfigMatchesCpu, synthetic-01, wind 0
     and 6 m/s), and reports the maximum difference of each;
  4. prints markdown tables (or writes them to --out) in the layout of docs/model/benchmarks.md.
"""

from __future__ import annotations

import argparse
import datetime
import platform
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
EXE = ".exe" if sys.platform == "win32" else ""
MEDIAN = re.compile(r"median of \d+: ([0-9.eE+-]+) s")
SCENARIO = re.compile(r"\[scenario\] (.+?): max \|p_cpu - p_gpu\| = ([0-9.]+) over seeds ([0-9 ]+), "
                      r"cells differing = (\d+), burned = (\d+)")
EQUIVALENCE = re.compile(r"\[equivalence\] (.+?) wind=(\d+) seed=(\d+): max \|p_cpu - p_gpu\| = ([0-9.]+), "
                         r"cells differing = (\d+) of (\d+) burned")
EQUIVALENCE_TESTS = "Cuda.Scenario*:Cuda.CalibratedConfigMatchesCpu"


def run(cmd: list[str], timeout: int = 3600) -> str:
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if result.returncode != 0:
        raise SystemExit(f"command failed ({result.returncode}): {' '.join(cmd)}\n{result.stdout}\n{result.stderr}")
    return result.stdout


def try_run(cmd: list[str]) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def cmake_cache(build: Path) -> dict[str, str]:
    values = {}
    for line in (build / "CMakeCache.txt").read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^([A-Za-z0-9_]+):[A-Z]+=(.*)$", line)
        if m:
            values[m.group(1)] = m.group(2)
    return values


def cxx_compiler(build: Path) -> str:
    """Compiler id and version from CMakeFiles/<cmake version>/CMakeCXXCompiler.cmake."""
    for path in sorted(build.glob("CMakeFiles/*/CMakeCXXCompiler.cmake")):
        text = path.read_text(encoding="utf-8", errors="replace")
        cid = re.search(r'set\(CMAKE_CXX_COMPILER_ID "([^"]*)"\)', text)
        ver = re.search(r'set\(CMAKE_CXX_COMPILER_VERSION "([^"]*)"\)', text)
        if cid:
            return f"{cid.group(1)} {ver.group(1) if ver else ''}".strip()
    return "unknown"


def cpu_name() -> str:
    if sys.platform == "win32":
        out = try_run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"])
        if out:
            return out.splitlines()[0].strip()
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or "unknown"


def environment(build: Path) -> dict[str, str]:
    cache = cmake_cache(build)
    gpu = try_run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"])
    nvcc = try_run(["nvcc", "--version"])
    nvcc_release = re.search(r"release ([0-9.]+), (V[0-9.]+)", nvcc)
    return {
        "date": datetime.date.today().isoformat(),
        "gpu": gpu.splitlines()[0] if gpu else "none found",
        "cuda": f"{nvcc_release.group(1)} ({nvcc_release.group(2)})" if nvcc_release else cache.get(
            "CMAKE_CUDA_COMPILER_VERSION", "unknown"),
        "cpu": cpu_name(),
        "os": f"{platform.system()} {platform.release()} ({platform.version()})",
        "cxx": cxx_compiler(build),
        "build_type": cache.get("CMAKE_BUILD_TYPE", "?"),
        "cuda_arch": cache.get("CMAKE_CUDA_ARCHITECTURES", "?"),
        "cuda_flags": "--fmad=false, no --use_fast_math (sim/CMakeLists.txt)",
        "cxx_flags": "/fp:precise (MSVC) or -ffp-contract=off (GCC, Clang)",
    }


def bench(build: Path, device: str, wind: float, landscape: Path | None, runs: int, size: int, members: int) -> float:
    cmd = [str(build / f"wildfire-bench{EXE}"), str(REPO / "config" / "spread_model.yaml"), str(runs), str(size),
           str(members), str(wind), device]
    if landscape is not None:
        cmd.append(str(landscape))
    out = run(cmd)
    m = MEDIAN.search(out)
    if not m:
        raise SystemExit(f"no median in wildfire-bench output:\n{out}")
    return float(m.group(1))


def scenarios(build: Path) -> list[tuple[str, str, str, str, str]]:
    exe = build / "tests" / f"wildfire_gpu_tests{EXE}"
    out = run([str(exe), f"--gtest_filter={EQUIVALENCE_TESTS}"])
    rows = [(f"{name} (model 0.3)", diff, seeds, differing, burned)
            for name, diff, seeds, differing, burned in SCENARIO.findall(out)]
    # The live model's test prints one line per wind and seed; fold the seeds of each wind into a row.
    live: dict[str, list[tuple[str, float, int, int]]] = {}
    for name, wind, seed, diff, differing, burned in EQUIVALENCE.findall(out):
        live.setdefault(f"{name}, wind {wind} m/s", []).append((seed, float(diff), int(differing), int(burned)))
    for name, runs in live.items():
        rows.append((name, f"{max(r[1] for r in runs):.6f}", " ".join(r[0] for r in runs),
                     str(max(r[2] for r in runs)), str(max(r[3] for r in runs))))
    # gtest prints each skip twice
    skipped = dict.fromkeys(re.findall(r"\[  SKIPPED \] (Cuda\.(?:Scenario\w+|CalibratedConfigMatchesCpu))", out))
    return rows + [(name, "skipped", "", "", "") for name in skipped]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--build", type=Path, default=REPO / "sim" / "build-cuda", help="CUDA build directory")
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--size", type=int, default=512)
    parser.add_argument("--members", type=int, default=500)
    parser.add_argument("--skip-equivalence", action="store_true")
    parser.add_argument("--out", type=Path, help="write the markdown here instead of stdout")
    args = parser.parse_args()

    env = environment(args.build)
    lines = [
        f"Measured {env['date']} with `python sim/bench/run_benchmarks.py --build {args.build.as_posix()}`.",
        "",
        "| Item | Value |",
        "|------|-------|",
        f"| GPU, driver, memory | {env['gpu']} |",
        f"| CUDA toolkit | {env['cuda']} |",
        f"| CPU | {env['cpu']} (CPU engine is single-threaded) |",
        f"| OS | {env['os']} |",
        f"| C++ compiler | {env['cxx']}, {env['build_type']}, {env['cxx_flags']} |",
        f"| CUDA flags | {env['cuda_flags']}, architectures {env['cuda_arch']} |",
        f"| Run | {args.size} x {args.size} cells of 30 m, {args.members} members, 400 steps, seed 42, "
        f"ignition at the centre, wind toward 225 degrees, median of {args.runs} runs of the full CLI "
        "pipeline (load, validate, simulate, write) |",
        "",
        "| Landscape | Wind | CPU, one thread | CUDA | Speed-up |",
        "|-----------|------|-----------------|------|----------|",
    ]
    cases: list[tuple[str, Path | None]] = [("generated (sum of sines)", None)]
    synthetic = args.build / "tests" / "synthetic-01"
    if (synthetic / "elevation.tif").exists():
        cases.append(("synthetic-01 (T-004)", synthetic))
    for label, landscape in cases:
        for wind in (6.0, 0.0):
            cpu = bench(args.build, "cpu", wind, landscape, args.runs, args.size, args.members)
            cuda = bench(args.build, "cuda", wind, landscape, args.runs, args.size, args.members)
            lines.append(f"| {label} | {wind:g} m/s | {cpu:.2f} s | {cuda:.3f} s | {cpu / cuda:.1f}x |")
            print(lines[-1], file=sys.stderr)

    if not args.skip_equivalence:
        lines += [
            "",
            "| Scenario | Seeds | Max abs difference | Cells differing (worst seed) | Burned cells (largest) |",
            "|----------|-------|--------------------|------------------------------|------------------------|",
        ]
        for name, diff, seeds, differing, burned in scenarios(args.build):
            lines.append(f"| {name} | {seeds} | {diff} | {differing} | {burned} |")

    text = "\n".join(lines) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
