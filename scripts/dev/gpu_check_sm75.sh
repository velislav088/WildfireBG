#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# GTX 1660 (sm_75) CUDA check (T-042). Builds the CUDA engine for compute capability 7.5, runs the
# GPU tests and the CPU-versus-CUDA benchmark, and writes one result file to paste back:
#
#   bash scripts/dev/gpu_check_sm75.sh                 # full run, writes gpu-check-sm75-result.md
#   bash scripts/dev/gpu_check_sm75.sh --check-only    # prerequisites only
#
# Options:
#   --check-only        check prerequisites, then stop
#   --build-dir DIR     build directory (default sim/build-sm75)
#   --out FILE          result file (default gpu-check-sm75-result.md in the repository root)
#   --jobs N            parallel build jobs (default: number of CPUs)
#   --arch N            CUDA architecture (default 75). Only for testing the script on another card.
#
# Needs no sudo. Network: the clone, plus CMake downloading the three pinned build dependencies
# (nlohmann/json, yaml-cpp, GoogleTest) from GitHub on the first configure. See docs/runbook.md.

set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BUILD="$REPO/sim/build-sm75"
OUT="$REPO/gpu-check-sm75-result.md"
ARCH=75
JOBS="$(nproc 2>/dev/null || echo 4)"
CHECK_ONLY=0

while [ $# -gt 0 ]; do
    case "$1" in
        --check-only) CHECK_ONLY=1 ;;
        --build-dir) BUILD="$2"; shift ;;
        --out) OUT="$2"; shift ;;
        --jobs) JOBS="$2"; shift ;;
        --arch) ARCH="$2"; shift ;;
        -h|--help) sed -n '4,18p' "$0"; exit 0 ;;
        *) echo "unknown option: $1 (see --help)" >&2; exit 2 ;;
    esac
    shift
done

LOG_DIR="$BUILD/check-logs"
missing=0
say()  { printf '%s\n' "$*"; }
fail() { printf 'MISSING: %s\n' "$*" >&2; missing=1; }

# ---- 1. Prerequisites ---------------------------------------------------------------------------
say "== Checking prerequisites"

if command -v nvidia-smi >/dev/null 2>&1; then
    if ! nvidia-smi >/dev/null 2>&1; then
        fail "nvidia-smi is installed but cannot talk to the driver. Is the NVIDIA driver loaded?"
    else
        GPU_LINE="$(nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader | head -n 1)"
        CAP="$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader 2>/dev/null | head -n 1 | tr -d ' ' || true)"
        say "GPU: $GPU_LINE (compute capability ${CAP:-unknown})"
        want="$((ARCH / 10)).$((ARCH % 10))"
        if [ -n "$CAP" ] && [ "$CAP" != "$want" ]; then
            fail "the first GPU has compute capability $CAP, but this build targets $want (sm_$ARCH)."
        fi
    fi
else
    fail "nvidia-smi not found. Install the NVIDIA driver for the GTX 1660."
fi

if ! command -v nvcc >/dev/null 2>&1 && [ -x /usr/local/cuda/bin/nvcc ]; then
    export PATH="/usr/local/cuda/bin:$PATH"
    say "Using nvcc from /usr/local/cuda/bin (added to PATH for this run)."
fi
if command -v nvcc >/dev/null 2>&1; then
    say "nvcc: $(nvcc --version | grep -o 'release [0-9.]*, V[0-9.]*' || echo unknown)"
else
    fail "nvcc not found. Install the CUDA toolkit (12.x or 13.x) and put its bin/ on PATH, e.g. export PATH=/usr/local/cuda/bin:\$PATH"
fi

if command -v cmake >/dev/null 2>&1; then
    CMAKE_VER="$(cmake --version | head -n 1 | grep -o '[0-9][0-9.]*' | head -n 1)"
    say "cmake: $CMAKE_VER"
    if [ "$(printf '%s\n3.24\n' "$CMAKE_VER" | sort -V | head -n 1)" != "3.24" ]; then
        fail "cmake $CMAKE_VER is too old. Need 3.24 or newer (pip install --user cmake works without sudo)."
    fi
else
    fail "cmake not found. Need 3.24 or newer (pip install --user cmake works without sudo)."
fi

if command -v c++ >/dev/null 2>&1 || command -v g++ >/dev/null 2>&1 || command -v cl >/dev/null 2>&1; then
    say "C++ compiler: $( (c++ --version 2>/dev/null || g++ --version 2>/dev/null || echo cl) | head -n 1)"
else
    fail "no C++ compiler (c++ or g++). Install build-essential or the GCC version your CUDA toolkit supports."
fi

# Prefer the first Python 3.10+ that also has numpy, so an activated venv wins over the system one.
PY=""; PY_NO_NUMPY=""
for candidate in python3 python; do
    command -v "$candidate" >/dev/null 2>&1 || continue
    "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null || continue
    if "$candidate" -c 'import numpy' 2>/dev/null; then PY="$candidate"; break; fi
    [ -z "$PY_NO_NUMPY" ] && PY_NO_NUMPY="$candidate"
done
if [ -n "$PY" ]; then
    say "python: $("$PY" --version 2>&1), numpy $("$PY" -c 'import numpy; print(numpy.__version__)')"
elif [ -n "$PY_NO_NUMPY" ]; then
    fail "numpy is missing for $PY_NO_NUMPY. The GPU tests generate the synthetic landscape with it. Without sudo: $PY_NO_NUMPY -m venv ~/wf-venv && ~/wf-venv/bin/pip install numpy && source ~/wf-venv/bin/activate, then run this script again."
else
    fail "python3 (3.10 or newer) not found. The GPU tests and the benchmark script need it."
fi

GENERATOR=()
if command -v ninja >/dev/null 2>&1; then GENERATOR=(-G Ninja); say "build tool: ninja";
elif command -v make >/dev/null 2>&1; then say "build tool: make";
else fail "neither ninja nor make found."; fi

if [ "$missing" -ne 0 ]; then
    say ""
    say "Stopped: install the items marked MISSING above, then run this script again."
    exit 1
fi
say "All prerequisites found."
[ "$CHECK_ONLY" -eq 1 ] && exit 0

mkdir -p "$LOG_DIR"
step() { say ""; say "== $1"; }
run_logged() {  # run_logged <log name> <command...>: keep the full output, show the tail on failure
    local log="$LOG_DIR/$1"; shift
    if ! "$@" >"$log" 2>&1; then
        say "FAILED: $*"; say "Last 40 lines of $log:"; tail -n 40 "$log"; return 1
    fi
}

# ---- 2. Build -----------------------------------------------------------------------------------
step "Configuring (sm_$ARCH, Release). The first run downloads the pinned dependencies."
run_logged configure.log cmake -S "$REPO/sim" -B "$BUILD" "${GENERATOR[@]}" -DCMAKE_BUILD_TYPE=Release \
    -DWILDFIRE_ENABLE_CUDA=ON "-DCMAKE_CUDA_ARCHITECTURES=$ARCH" "-DPython3_EXECUTABLE=$(command -v "$PY")"
step "Building with $JOBS jobs"
run_logged build.log cmake --build "$BUILD" --parallel "$JOBS"

# ---- 3. GPU tests -------------------------------------------------------------------------------
step "Running the GPU tests (ctest -L gpu)"
GPU_TESTS_OK=1
ctest --test-dir "$BUILD" -L gpu --output-on-failure >"$LOG_DIR/ctest-gpu.log" 2>&1 || GPU_TESTS_OK=0
grep -E 'tests passed|tests failed|Total Test time' "$LOG_DIR/ctest-gpu.log" || true
GTEST_BIN="$BUILD/tests/wildfire_gpu_tests"
[ -x "$GTEST_BIN.exe" ] && GTEST_BIN="$GTEST_BIN.exe"
"$GTEST_BIN" --gtest_brief=1 >"$LOG_DIR/gtest-gpu.log" 2>&1 || true
SKIPPED="$(grep -c '^\[  SKIPPED \]' "$LOG_DIR/gtest-gpu.log" || true)"
grep -q 'no CUDA device' "$LOG_DIR/gtest-gpu.log" && NO_DEVICE=1 || NO_DEVICE=0

# ---- 4. Benchmark and equivalence ---------------------------------------------------------------
step "Running sim/bench/run_benchmarks.py (CPU against CUDA, then the equivalence scenarios)"
BENCH_OK=1
run_logged benchmark.log "$PY" "$REPO/sim/bench/run_benchmarks.py" --build "$BUILD" --out "$LOG_DIR/benchmark.md" \
    || BENCH_OK=0

# Largest |p_cpu - p_gpu| over the equivalence scenarios that ran (column 3 of the scenario table).
MAX_DIFF="n/a"
if [ "$BENCH_OK" -eq 1 ]; then
    MAX_DIFF="$(awk -F'|' '/^\| / && $4 ~ /^ *[0-9.]+ *$/ { v=$4+0; if (v>m) m=v; n++ } END { if (n) printf "%g", m; else print "n/a" }' \
        "$LOG_DIR/benchmark.md")"
fi
if [ "$MAX_DIFF" = "n/a" ]; then VERDICT="NOT MEASURED"
elif awk -v d="$MAX_DIFF" 'BEGIN { exit !(d <= 0.01) }'; then VERDICT="PASS (tolerance 0.01)"
else VERDICT="FAIL: above the 0.01 tolerance. Do not change anything; paste this file back."; fi

# ---- 5. Result file -----------------------------------------------------------------------------
COMMIT="$(git -C "$REPO" rev-parse --short HEAD 2>/dev/null || echo unknown)"
{
    echo "# CUDA check result: ${GPU_LINE%%,*} (sm_$ARCH)"
    echo
    echo "Script: \`scripts/dev/gpu_check_sm75.sh\` at commit \`$COMMIT\`, $(date -u +%Y-%m-%dT%H:%M:%SZ)."
    echo
    echo "## Summary"
    echo
    echo "| Item | Value |"
    echo "|------|-------|"
    echo "| GPU (name, driver, memory) | $GPU_LINE |"
    echo "| Compute capability | ${CAP:-unknown} (built for sm_$ARCH) |"
    echo "| CUDA toolkit | $(nvcc --version | grep -o 'release [0-9.]*, V[0-9.]*' || echo unknown) |"
    echo "| OS | $(uname -srm) |"
    echo "| GPU tests (ctest -L gpu) | $([ "$GPU_TESTS_OK" -eq 1 ] && echo passed || echo FAILED), $SKIPPED skipped GoogleTest cases$([ "$NO_DEVICE" -eq 1 ] && echo ', NO CUDA DEVICE SEEN') |"
    echo "| Equivalence, max abs difference | $MAX_DIFF: $VERDICT |"
    echo "| Benchmark | $([ "$BENCH_OK" -eq 1 ] && echo completed || echo FAILED, see the log tail below) |"
    echo
    echo "## Benchmark and equivalence (sim/bench/run_benchmarks.py)"
    echo
    if [ "$BENCH_OK" -eq 1 ]; then cat "$LOG_DIR/benchmark.md"; else echo '```'; tail -n 40 "$LOG_DIR/benchmark.log"; echo '```'; fi
    echo
    echo "## ctest -L gpu (summary)"
    echo
    echo '```'
    grep -E 'Test +#|tests passed|tests failed|Total Test time' "$LOG_DIR/ctest-gpu.log" || tail -n 30 "$LOG_DIR/ctest-gpu.log"
    echo '```'
    if [ "$SKIPPED" -gt 0 ]; then
        echo
        echo "Skipped GoogleTest cases (the Kresna scenario skips when its tile is not built; that is expected):"
        echo
        echo '```'
        grep -A1 '^\[  SKIPPED \]' "$LOG_DIR/gtest-gpu.log" | head -n 20
        echo '```'
    fi
} >"$OUT"

say ""
say "== Done. Result: $OUT"
say "Paste the whole file back. Full logs are in $LOG_DIR."
[ "$GPU_TESTS_OK" -eq 1 ] && [ "$BENCH_OK" -eq 1 ] || exit 1
