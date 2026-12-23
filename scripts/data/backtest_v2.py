#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run and score the Kresna back-test v2 exactly as pre-registered (A2, ADR-0029 items 18 to 20).

  R=<full hash of the commit that added the plan to origin/main>
  python scripts/data/backtest_v2.py build --registration $R --build <new directory>
  python scripts/data/backtest_v2.py run --registration $R --build <directory> --out <set>
  python scripts/data/backtest_v2.py run --registration $R --build <directory> --out <cpu set> --device cpu
  python scripts/data/backtest_v2.py score --registration $R --runs <set> --cpu-runs <cpu set> --out <results>
  python scripts/data/backtest_v2.py confirm --registration $R --results <results> --repeat <results of the repeat>

The protocol is docs/model/backtest-v2-plan.md. This file is its executable form: the run list, the
scores, the references and the pass and fail thresholds below are frozen with it.

- Every command refuses to work unless the plan, this script, everything it imports, the inputs
  manifest, the config and the engine source are identical to the registration, so nothing can run
  before the protocol is merged.
- `build` compiles the engine from this checkout with fixed options, in a new directory. `run` only
  starts an engine that `build` made. On Windows, call `build` after vcvars64.bat.
- `run` writes complete.json, with the SHA-256 of every file, only after every call succeeded and
  every output passed its checks. `--device cpu` runs only the primary run, for the check against CUDA.
- `score` repeats all checks and writes scores and grades per run, but no verdict.
- `confirm` compares them with the repeat, a second set from another build, and writes the verdict.

A run is two engine calls that differ only in `horizons_min`: 12 overpasses, at most 6 horizons per
call. Their final rasters must be byte-identical, which shows that they are the same ensemble.

Needs numpy and rasterio (scripts/data/requirements.txt).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import uuid
from dataclasses import dataclass
from fractions import Fraction
from itertools import pairwise
from pathlib import Path

import backtest_v2_inputs as bi
import compare_burned_area as cba
import fetch_overpasses
import numpy as np

REPO = bi.REPO
BUILD_RECORD, CALLS, COMPLETE = "backtest-build.json", "calls.jsonl", "complete.json"
MODEL_VERSION = "0.4-calibrated"
MEMBERS = 500  # as back-test v1
PRIMARY_SEED = 42
ENGINE_VERSION = "0.3.0"
BUILD_OPTIONS = ("-DCMAKE_BUILD_TYPE=Release", "-DWILDFIRE_ENABLE_CUDA=ON", "-DCMAKE_CUDA_ARCHITECTURES=120",
                 "-DWILDFIRE_BUILD_TESTS=OFF")
GPU = "cuda:NVIDIA GeForce RTX 5050 Laptop GPU"  # compute capability 12.0, the only target of the build
COMPILERS = {"CXX": "MSVC", "CUDA": "NVIDIA"}
# Variables that choose another compiler or add flags without being seen in BUILD_OPTIONS; also CMAKE_*.
BUILD_VARIABLES = ("CC", "CXX", "CUDACXX", "CUDAHOSTCXX", "CFLAGS", "CXXFLAGS", "CUDAFLAGS", "CUDAARCHS", "LDFLAGS",
                   "CL", "_CL_", "LINK", "_LINK_", "NVCC_PREPEND_FLAGS", "NVCC_APPEND_FLAGS", "NVCC_CCBIN")
FUEL_LABEL = {"prefire": "2016 fuels, made partly from images after the fire",
              "postfire": "2019 fuels, after the fire"}
REPLICATE_SEEDS = (43, 44)
FIRST_IGNITION_SEED = 101
MAX_HORIZONS = 6  # per engine call (docs/engine-interface.md)
HEADLINE = 0.5
THRESHOLDS = (0.3, 0.5, 0.7)

CPU_TOLERANCE_MEMBERS = MEMBERS // 100  # 0.01 (docs/model/spread-model.md), counted in members
FIRST_HOURS_MIN = 180

# Pass and fail thresholds (docs/model/backtest-v2-plan.md, "Pass and fail"). Exact fractions, so
# that a score on a threshold is not decided by rounding.
TIMING_PASS, TIMING_FAIL, TIMING_MARGIN = Fraction(1, 2), Fraction(1, 4), Fraction(1, 10)
SHAPE_PASS, SHAPE_FAIL = Fraction(3, 10), Fraction(3, 20)

OBSERVED = REPO / "data/landscapes/kresna/observed_burned_2017.tif"
CONFIG = REPO / "config/spread_model.yaml"
PINS = {
    "config": "d0ee30f1f8bfcf4f04001619d0e385b133471e3faa60dc0ecc2fdcea0f71273d",
    "inputs": "64d972874d24ac1cc8ae985be27c33fec06cd6e1cee022b23d4d6a8ce1e9be4a",
    "observed": "913303315b35097d36a8584563c95a2b11847057f1f4977942401657fe6058a2",
    "postfire": "ca2ce0773548b663947bacf7f185331c751be72e9f16e549aff20877d1326eeb",
}
PLAN = "docs/model/backtest-v2-plan.md"
FROZEN = (
    PLAN,
    "scripts/data/backtest_v2.py",
    "scripts/data/backtest_v2_inputs.py",
    "scripts/data/compare_burned_area.py",
    "scripts/data/fetch_era5_wind.py",
    "scripts/data/fetch_firms.py",
    "scripts/data/fetch_overpasses.py",
    "data/landscapes/kresna/backtest-v2-inputs.json",
    "config/spread_model.yaml",
    "sim/src",
    "sim/include",
    "sim/CMakeLists.txt",
)


class BacktestError(Exception):
    pass


@dataclass(frozen=True)
class Run:
    name: str
    role: str
    landscape: str  # "prefire" (2016 fuels) or "postfire" (2019 fuels)
    row: int
    col: int
    seed: int
    wind: dict
    members: int = MEMBERS


@dataclass(frozen=True)
class Pass:
    minutes: int
    blocks: list  # one footprint (cells) per detection of this fire; None when off the grid


# ---- The run list ------------------------------------------------------------------------------


def pass_minutes(inputs: dict) -> list[int]:
    return [p["minutes_after_t0"] for p in inputs["scored_passes_in_window"]]


def run_list(inputs: dict) -> list[Run]:
    cell = inputs["ignition"]["primary_cell"]
    row, col = cell["row"], cell["col"]
    era5 = {"wind_series": inputs["wind"]["wind_series"]}
    calm = {"wind": {"speed_ms": 0.0, "toward_deg": 0.0}}
    runs = [Run("primary", "primary", "prefire", row, col, PRIMARY_SEED, era5)]
    runs += [Run(f"seed-{s}", "seed", "prefire", row, col, s, era5) for s in REPLICATE_SEEDS]
    for i, detection in enumerate(inputs["ignition"]["detections"]):
        c = detection["nearest_burnable_cell"]
        runs.append(Run(f"ignition-{i + 1:02d}", "ignition", "prefire", c["row"], c["col"],
                        FIRST_IGNITION_SEED + i, era5))
    runs.append(Run("fuels-2019", "fuels", "postfire", row, col, PRIMARY_SEED, era5))
    runs.append(Run("calm", "wind", "prefire", row, col, PRIMARY_SEED, calm))
    return runs


def requests(run: Run, minutes: list[int]) -> list[dict]:
    return [{
        "schema_version": 2,
        "ignition": {"row": run.row, "col": run.col},
        **run.wind,
        "ensemble": {"size": run.members, "seed": run.seed},
        "max_steps": bi.MAX_STEPS,
        "horizons_min": minutes[i:i + MAX_HORIZONS],
    } for i in range(0, len(minutes), MAX_HORIZONS)]


# ---- References ---------------------------------------------------------------------------------


def disc(shape: tuple[int, int], row: int, col: int, cells: int) -> np.ndarray:
    """The `cells` cells nearest (row, col), burnable or not; ties take the lowest row, then column."""
    rows, cols = np.indices(shape)
    d2 = ((rows - row) ** 2 + (cols - col) ** 2).ravel()
    mask = np.zeros(d2.size, dtype=bool)
    mask[np.argsort(d2, kind="stable")[:cells]] = True
    return mask.reshape(shape)


def static_area(shape: tuple[int, int], blocks: list) -> np.ndarray:
    """"No spread": the cells of the time-zero footprints, unchanged for 48 hours."""
    mask = np.zeros(shape, dtype=bool)
    for b in blocks:
        if b is not None:
            mask[b.row0:b.row1 + 1, b.col0:b.col1 + 1] = True
    return mask


def combined(probabilities: list[np.ndarray]) -> np.ndarray:
    """Chance that at least one of several independent starts burned the cell."""
    none = np.ones(probabilities[0].shape, dtype=np.float64)
    for p in probabilities:
        none *= 1.0 - p.astype(np.float64)
    return 1.0 - none


# ---- Scores and grades ---------------------------------------------------------------------------


def pass_hits(passes: list[Pass], state: dict[int, np.ndarray]) -> list[int]:
    return [sum(b is not None and bi.is_hit(state[p.minutes], b, HEADLINE) for b in p.blocks) for p in passes]


def grade_timing(hits: int, static_hits: int, disc_hits: int, detections: int) -> str:
    rate, static = Fraction(hits, detections), Fraction(static_hits, detections)
    if rate < TIMING_FAIL or rate <= static:
        return "fail"
    if rate >= TIMING_PASS and rate - static >= TIMING_MARGIN and hits > disc_hits:
        return "pass"
    return "inconclusive"


def overlap(predicted: np.ndarray, truth: np.ndarray) -> Fraction:
    """The Jaccard index as an exact fraction of cells."""
    union = int(np.logical_or(predicted, truth).sum())
    return Fraction(int(np.logical_and(predicted, truth).sum()), union) if union else Fraction(0)


def grade_shape(jaccard: Fraction, static_jaccard: Fraction, disc_jaccard: Fraction) -> str:
    if jaccard < SHAPE_FAIL or jaccard <= static_jaccard:
        return "fail"
    if jaccard >= SHAPE_PASS and jaccard > disc_jaccard:
        return "pass"
    return "inconclusive"


def over_seeds(primary: str, replicates: list[str]) -> str:
    """The grade of one score: the primary run's, unless another seed gives another grade."""
    return primary if all(r == primary for r in replicates) else "inconclusive"


def overall(timing: str, shape: str) -> str:
    """The verdict, from the two grades after `over_seeds`."""
    if "fail" in (timing, shape):
        return "fail"
    return "pass" if timing == shape == "pass" else "inconclusive"


# ---- Files ----------------------------------------------------------------------------------------


def check_pin(name: str, path: Path) -> None:
    if bi.sha256_file(path) != PINS[name]:
        raise BacktestError(f"{path} is not the pre-registered file ({name})")


def check_inputs(inputs: dict) -> None:
    check_pin("observed", OBSERVED)
    check_pin("postfire", bi.DEFAULTS["postfire"] / "manifest.json")
    if bi.sha256_file(bi.DEFAULTS["prefire"] / "manifest.json") != inputs["landscape"]["manifest_sha256"]:
        raise BacktestError("the pre-fire landscape is not the pre-registered one")
    for source in inputs["sources"]:
        path = REPO / source["file"]
        if source["id"] in ("D8", "D9") and bi.sha256_file(path) != source["sha256"]:
            raise BacktestError(f"{source['file']} is not the pre-registered file")


def load_inputs() -> dict:
    check_pin("inputs", bi.DEFAULTS["out"])
    inputs = json.loads(bi.DEFAULTS["out"].read_text(encoding="utf-8"))
    check_inputs(inputs)
    return inputs


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=1) + "\n", encoding="utf-8", newline="\n")


def git(where: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(where), *args], capture_output=True, text=True, check=False)


def check_frozen(registration: str) -> None:
    """`registration` must be the commit that added the plan to main, and the protocol must be unchanged."""
    if git(REPO, "rev-parse", "--is-shallow-repository").stdout.strip() != "false":
        raise BacktestError("this checkout has no full history, so the registration cannot be checked")
    added = git(REPO, "log", "--first-parent", "--diff-filter=A", "--format=%H", "origin/main", "--", PLAN)
    commits = added.stdout.split()
    if not commits:
        raise BacktestError(f"{PLAN} is not on origin/main: merge the protocol before any run")
    if registration != commits[-1]:
        raise BacktestError(f"the registration is {commits[-1]}, not {registration}")
    if git(REPO, "diff", "--quiet", registration, "--", *FROZEN).returncode != 0:
        raise BacktestError("a protocol file differs from the registration")
    if git(REPO, "status", "--porcelain", "--", *FROZEN).stdout.strip():
        raise BacktestError("there are uncommitted or extra files among the protocol files")


def toolchain(build: Path) -> dict:
    """Compilers, versions, effective flags and commands, from CMake's own files. Refuses other compilers."""
    cache = dict(re.findall(r"^(\w+):\w+=(.*)$", (build / "CMakeCache.txt").read_text(encoding="utf-8"), re.MULTILINE))
    out = {k: cache.get(k, "") for k in ("CMAKE_BUILD_TYPE", "CMAKE_CXX_FLAGS", "CMAKE_CXX_FLAGS_RELEASE",
                                         "CMAKE_CUDA_FLAGS", "CMAKE_CUDA_FLAGS_RELEASE", "CMAKE_CUDA_ARCHITECTURES")}
    for language, expected in COMPILERS.items():
        text = next(build.glob(f"CMakeFiles/*/CMake{language}Compiler.cmake")).read_text(encoding="utf-8")
        for key in ("ID", "VERSION"):
            name = f"CMAKE_{language}_COMPILER_{key}"
            out[name] = re.search(rf'set\({name} "([^"]*)"\)', text).group(1)
        if out[f"CMAKE_{language}_COMPILER_ID"] != expected:
            raise BacktestError(f"the {language} compiler is not {expected}")
        if re.search(rf'set\(CMAKE_{language}_COMPILER_ARG1 "[^"]+"\)', text):
            raise BacktestError(f"the {language} compiler has extra arguments")
    ninja = (build / "build.ninja").read_text(encoding="utf-8")
    out["compile_flags"] = sorted({f.strip() for f in re.findall(r"^  FLAGS = (.*)$", ninja, re.MULTILINE)})
    rules = (build / "CMakeFiles/rules.ninja").read_text(encoding="utf-8")
    commands = re.findall(r"^rule (?:CXX|CUDA)_COMPILER\S*\n(?:  .*\n)*?  command = (.*)$", rules, re.MULTILINE)
    out["compile_commands"] = sorted({without_home(c) for c in commands})
    return out


def without_home(command: str) -> str:
    """The results are public: a path inside the user's profile is written with ~."""
    home = Path.home()
    for text in (str(home), home.as_posix(), str(home).replace("\\", "\\\\")):
        command = re.sub(re.escape(text), "~", command, flags=re.IGNORECASE)
    return command


def build_command(args: argparse.Namespace) -> None:
    check_frozen(args.registration)
    present = sorted(v for v in os.environ if v.upper() in BUILD_VARIABLES or v.upper().startswith("CMAKE_"))
    if present:
        raise BacktestError(f"unset these variables first, they change the build: {', '.join(present)}")
    target = args.build.resolve()
    if target.exists():
        raise BacktestError(f"{target} exists; the engine is built in a new directory")
    for command in (["cmake", "-S", str(REPO / "sim"), "-B", str(target), "-G", "Ninja", *BUILD_OPTIONS],
                    ["cmake", "--build", str(target), "--parallel", "6"]):
        done = subprocess.run(command, capture_output=True, text=True, check=False)
        if done.returncode != 0:
            raise BacktestError(f"{' '.join(command[:2])} failed: {(done.stdout + done.stderr)[-800:]}")
    check_frozen(args.registration)  # the source did not change during the build
    engine = next(p for p in (target / "wildfire-sim.exe", target / "wildfire-sim") if p.is_file())
    record = {"registration": args.registration, "build_id": uuid.uuid4().hex, "options": list(BUILD_OPTIONS),
              "toolchain": toolchain(target),
              "engine": engine.name, "engine_sha256": bi.sha256_file(engine),
              "engine_commit": git(REPO, "rev-parse", "--short=7", "HEAD").stdout.strip()}
    write_json(target / BUILD_RECORD, record)
    print(json.dumps(record))


def load_engine(build: Path, registration: str) -> tuple[Path, dict]:
    """The absolute path of the engine that `build` made, and its record."""
    record = read_json(build / BUILD_RECORD)
    engine = (build / record["engine"]).resolve()
    if record["registration"] != registration or record["options"] != list(BUILD_OPTIONS):
        raise BacktestError(f"{build} was not built for this registration")
    if bi.sha256_file(engine) != record["engine_sha256"]:
        raise BacktestError(f"{engine} changed after it was built")
    return engine, record


def call_engine(engine: Path, landscape: Path, request: dict, out: Path, device: str) -> int:
    out.mkdir(parents=True)
    request_path = out.with_suffix(".request.json")
    write_json(request_path, request)
    done = subprocess.run([str(engine), "run", "--config", str(CONFIG), "--request", str(request_path),
                           "--landscape", str(landscape), "--out", str(out), "--device", device,
                           "--max-steps", str(bi.MAX_STEPS)], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        print(f"{out}: engine exit {done.returncode}: {done.stdout.strip()[-300:]}", file=sys.stderr)
    return done.returncode


def expected_calls(runs: list[Run], minutes: list[int]) -> list[dict]:
    return [{"run": r.name, "part": k + 1, "exit": 0} for r in runs for k in range(len(requests(r, minutes)))]


def hash_set(root: Path) -> dict[str, str]:
    """SHA-256 of every file of a set except its completion record."""
    return {p.relative_to(root).as_posix(): bi.sha256_file(p)
            for p in sorted(root.rglob("*")) if p.is_file() and p.name != COMPLETE}


def runs_for(device: str, inputs: dict) -> list[Run]:
    return [r for r in run_list(inputs) if device == "cuda" or r.name == "primary"]


def run_command(args: argparse.Namespace) -> None:
    check_frozen(args.registration)
    inputs = load_inputs()
    check_pin("config", CONFIG)
    engine, build = load_engine(args.build, args.registration)
    build = {**build, "device": args.device, "set_id": uuid.uuid4().hex}
    minutes = pass_minutes(inputs)
    args.out.mkdir(parents=True, exist_ok=True)
    if any(args.out.iterdir()):
        raise BacktestError(f"{args.out} is not empty; a set is repeated whole, in a new directory")
    write_json(args.out / "build.json", build)
    print(json.dumps(build), flush=True)
    observed = cba.read(str(OBSERVED))
    runs = runs_for(args.device, inputs)
    for run in runs:
        for k, request in enumerate(requests(run, minutes)):
            out = args.out / run.name / f"part{k + 1}"
            code = call_engine(engine, bi.DEFAULTS[run.landscape], request, out, args.device)
            with (args.out / CALLS).open("a", encoding="utf-8", newline="\n") as log:
                log.write(json.dumps({"run": run.name, "part": k + 1, "exit": code}) + "\n")
            if code != 0:
                raise BacktestError(f"{run.name}, part {k + 1}: the engine failed; this set is void")
        load_run(args.out, run, inputs, build, observed)
        print(f"{run.name}: complete and valid", flush=True)
    write_json(args.out / COMPLETE, {"set_id": build["set_id"], "files": hash_set(args.out)})
    print("the set is complete")


def check_manifest(manifest: dict, run: Run, request: dict, landscape_sha256: str, build: dict) -> None:
    """The engine's own record must describe exactly the pre-registered call."""
    device = str(manifest.get("device"))
    expected = {
        "config_sha256": PINS["config"], "landscape_sha256": landscape_sha256, "request": request,
        "ensemble_completed": run.members, "model_version": MODEL_VERSION, "time_step_s": bi.TIME_STEP_S,
        "engine_version": ENGINE_VERSION, "engine_commit": build["engine_commit"],
        "horizons": [{"minutes": m, "file": f"burn_probability_{m}min.tif"} for m in request["horizons_min"]],
    }
    wrong = [k for k, v in expected.items() if manifest.get(k) != v]
    if device != ("cpu" if build["device"] == "cpu" else GPU):
        wrong.append("device")
    if wrong:
        raise BacktestError(f"{run.name}: the run is not the pre-registered one ({', '.join(wrong)})")


def read_probability(path: Path, observed: cba.Grid) -> np.ndarray:
    """Members that burned the cell, divided by all members, in double precision (the file is float32)."""
    raster = cba.read(str(path))
    cba.check_same_grid(raster, observed)
    counts = np.rint(raster.values.astype(np.float64) * MEMBERS)
    if not (np.isfinite(counts).all() and counts.min() >= 0 and counts.max() <= MEMBERS
            and np.array_equal((counts / MEMBERS).astype(np.float32), raster.values.astype(np.float32))):
        raise BacktestError(f"{path} does not hold fractions of {MEMBERS} members")
    return counts / MEMBERS


def load_run(root: Path, run: Run, inputs: dict, build: dict,
             observed: cba.Grid) -> tuple[dict[int, np.ndarray], np.ndarray, list[dict]]:
    """Burn probability at every overpass and at 48 hours, and both manifests, after every check."""
    landscape = inputs["landscape"]["manifest_sha256"] if run.landscape == "prefire" else PINS["postfire"]
    state, manifests, finals = {}, [], []
    for k, request in enumerate(requests(run, pass_minutes(inputs))):
        part = root / run.name / f"part{k + 1}"
        manifest = json.loads((part / "run_manifest.json").read_text(encoding="utf-8"))
        check_manifest(manifest, run, request, landscape, build)
        manifests.append(manifest)
        finals.append((part / "burn_probability.tif").read_bytes())
        for m in request["horizons_min"]:
            state[m] = read_probability(part / f"burn_probability_{m}min.tif", observed)
    if len(set(finals)) != 1:
        raise BacktestError(f"{run.name}: the two calls did not give the same final raster")
    final = read_probability(root / run.name / "part1" / "burn_probability.tif", observed)
    series = [state[m] for m in sorted(state)] + [final]
    if any((later < earlier).any() for earlier, later in pairwise(series)):
        raise BacktestError(f"{run.name}: burn probability falls with time")
    return state, final, manifests


def load_set(root: Path, device: str, registration: str, inputs: dict, observed: cba.Grid) -> tuple[dict, dict]:
    """The build record and every run of a complete, untouched set."""
    build = read_json(root / "build.json")
    if build["device"] != device or build["registration"] != registration:
        raise BacktestError(f"{root} is not a {device} set of this registration")
    if read_json(root / COMPLETE) != {"set_id": build["set_id"], "files": hash_set(root)}:
        raise BacktestError(f"{root}: files were added, removed or changed after the set was completed")
    runs = runs_for(device, inputs)
    calls = [json.loads(line) for line in (root / CALLS).read_text(encoding="utf-8").splitlines()]
    if calls != expected_calls(runs, pass_minutes(inputs)):
        raise BacktestError(f"{root}: the call log is not the pre-registered list of successful calls")
    build["complete_sha256"] = bi.sha256_file(root / COMPLETE)  # it lists the SHA-256 of every file of the set
    return build, {r.name: load_run(root, r, inputs, build, observed) for r in runs}


# ---- Scoring ---------------------------------------------------------------------------------------


def scored_passes(inputs: dict, grid: bi.Grid) -> tuple[list[Pass], list[dict]]:
    """The passes after time zero with this fire's detections, and what is known of each."""
    t0 = dt.datetime.strptime(inputs["time_zero"]["utc"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.UTC)
    overpasses = fetch_overpasses.group_passes(fetch_overpasses.load(bi.DEFAULTS["overpasses"]))
    passes, info = [], []
    for fire, _ in bi.later_passes(bi.load_detections(bi.DEFAULTS["firms"]), grid, t0):
        first = min(d.time for d in fire)
        gaps = []
        for d in fire:
            lat, lon = float(d.row["latitude"]), float(d.row["longitude"])
            previous = fetch_overpasses.previous_pass(overpasses, lat, lon, d.time, d.platform)
            if previous is not None:
                gaps.append(fetch_overpasses.gap_minutes(previous, d.time, lat, lon))
        passes.append(Pass(bi.minutes_after(t0, first), [bi.footprint_block(d.rect, grid) for d in fire]))
        info.append({"platform": fire[0].platform, "utc": first.strftime("%Y-%m-%dT%H:%MZ"),
                     "minutes_after_t0": passes[-1].minutes, "detections": len(fire),
                     "gap_to_previous_overpass_min": [round(min(gaps)), round(max(gaps))] if gaps else None})
    counts = [p["fire_detections"] for p in inputs["scored_passes_in_window"]]
    if [p.minutes for p in passes] != pass_minutes(inputs) or [len(p.blocks) for p in passes] != counts:
        raise BacktestError("the scored passes differ from the inputs manifest")
    return passes, info


def score_state(state: dict[int, np.ndarray], final: np.ndarray, observed: cba.Grid, passes: list[Pass],
                static: np.ndarray, centre: tuple[int, int], graded: bool = True) -> dict:
    """Every score of one run, with the scores of the two references beside it."""
    shape = observed.values.shape
    truth = observed.values > 0
    ha = observed.cell_ha
    burned = final >= HEADLINE
    discs = {p.minutes: disc(shape, *centre, int((state[p.minutes] >= HEADLINE).sum())) for p in passes}
    hits = {"model": pass_hits(passes, state),
            "no_spread": pass_hits(passes, {p.minutes: static for p in passes}),
            "circle": pass_hits(passes, discs)}
    total = sum(len(p.blocks) for p in passes)
    early = [i for i, p in enumerate(passes) if p.minutes <= FIRST_HOURS_MIN]
    areas = {"model": burned, "no_spread": static, "circle": disc(shape, *centre, int(burned.sum()))}
    jaccard = {k: overlap(v, truth) for k, v in areas.items()}
    seen = static | static_area(shape, [b for p in passes for b in p.blocks])
    out = {
        "timing": {
            "detections": total,
            "hits": {k: sum(v) for k, v in hits.items()},
            "rate": {k: round(sum(v) / total, 4) for k, v in hits.items()},
            "hits_per_pass": hits,
            "first_three_hours": {"detections": sum(len(passes[i].blocks) for i in early),
                                  "hits": {k: sum(v[i] for i in early) for k, v in hits.items()}},
            "burned_cells_per_pass": [int((state[p.minutes] >= HEADLINE).sum()) for p in passes],
        },
        "shape": {
            "jaccard": {k: round(float(v), 4) for k, v in jaccard.items()},
            "cells": {k: {"both": int((v & truth).sum()), "either": int((v | truth).sum())} for k, v in areas.items()},
            "model_at_other_thresholds": {
                f"{t:g}": {"jaccard": round(float(overlap(final >= t, truth)), 4),
                           "both": int(((final >= t) & truth).sum()), "either": int(((final >= t) | truth).sum())}
                for t in THRESHOLDS if t != HEADLINE},
            "burned_cells": {f"{t:g}": int((final >= t).sum()) for t in THRESHOLDS},
            "area_ha": {f"{t:g}": round(float((final >= t).sum() * ha), 1) for t in THRESHOLDS},
        },
        "expected_burned_ha": round(float(final.sum() * ha), 1),  # for display; see burned_member_cells
        "cells_outside_every_footprint": int((burned & ~seen).sum()),
        "area_outside_every_footprint_ha": round(float((burned & ~seen).sum() * ha), 1),
    }
    if graded:
        h = out["timing"]["hits"]
        out["timing"]["grade"] = grade_timing(h["model"], h["no_spread"], h["circle"], total)
        out["shape"]["grade"] = grade_shape(jaccard["model"], jaccard["no_spread"], jaccard["circle"])
    return out


def largest_difference(a: tuple, b: tuple) -> int:
    """Largest difference in burned members, over all cells of the 12 overpass rasters and the 48-hour raster."""
    pairs = [(a[0][m], b[0][m]) for m in a[0]] + [(a[1], b[1])]
    return max(int(np.abs(np.rint(x * MEMBERS) - np.rint(y * MEMBERS)).max()) for x, y in pairs)


def score_command(args: argparse.Namespace) -> None:
    check_frozen(args.registration)
    inputs = load_inputs()
    check_pin("config", CONFIG)
    grid = bi.load_grid(bi.DEFAULTS["prefire"])
    observed = cba.read(str(OBSERVED))
    build, loaded = load_set(args.runs, "cuda", args.registration, inputs, observed)  # all checks come first
    cpu_build, cpu = load_set(args.cpu_runs, "cpu", args.registration, inputs, observed)
    if cpu_build["build_id"] != build["build_id"]:
        raise BacktestError("the CPU and CUDA sets are from different builds")
    difference = largest_difference(loaded["primary"], cpu["primary"])

    passes, info = scored_passes(inputs, grid)
    cells = [d["footprint_cells"] for d in inputs["ignition"]["detections"]]
    static = static_area(observed.values.shape, [bi.Block(*c["rows"], *c["cols"]) for c in cells])
    runs = run_list(inputs)
    results = {}
    for run in runs:
        state, final, _ = loaded[run.name]
        results[run.name] = {"burned_member_cells": int(np.rint(final * MEMBERS).sum()), "role": run.role, "ignition": [run.row, run.col], "seed": run.seed,
                             "members": run.members, "fuels": FUEL_LABEL[run.landscape],
                             **score_state(state, final, observed, passes, static, (run.row, run.col))}
    starts = [loaded[r.name] for r in runs if r.role == "ignition"]
    results["all-ten-starts"] = {
        "role": "combined", "note": "1 - product of (1 - p) over the ten ignition runs; not graded",
        "fuels": FUEL_LABEL["prefire"],
        **score_state({p.minutes: combined([s[0][p.minutes] for s in starts]) for p in passes},
                      combined([s[1] for s in starts]), observed, passes, static, (runs[0].row, runs[0].col),
                      graded=False)}
    write_json(args.out, {
        "schema_version": 1,
        "plan": PLAN,
        "registration": args.registration,
        "pins": PINS,
        "verdict": None,
        "status": "provisional: no verdict before the repeat is confirmed",
        "cpu_check": {"largest_difference_members": difference, "tolerance_members": CPU_TOLERANCE_MEMBERS,
                      "agrees": difference <= CPU_TOLERANCE_MEMBERS},
        "observed_ha": round(float((observed.values > 0).sum() * observed.cell_ha), 1),
        "no_spread_area_ha": round(float(static.sum() * observed.cell_ha), 1),
        "passes": info,
        "runs": results,
        "provenance": {"cuda": build, "cpu": cpu_build, "calls": {
            name: [{k: m[k] for k in ("engine_version", "engine_commit", "device", "started_at", "runtime_ms")}
                   for m in manifests] for name, (_, _, manifests) in {**loaded, "primary-cpu": cpu["primary"]}.items()}},
    })
    print(f"provisional; largest CPU-CUDA difference {difference} of {MEMBERS} members")
    for name, result in results.items():
        t, j = result["timing"], result["shape"]
        print(f"{name}: timing {t['hits']} of {t['detections']} {t.get('grade', '')}; "
              f"Jaccard {j['jaccard']} {j.get('grade', '')}; {j['area_ha']['0.5']} ha; {result['fuels']}")


SCORED = ("schema_version", "plan", "registration", "pins", "observed_ha", "no_spread_area_ha", "passes", "runs")


def registered_scores(document: dict) -> dict:
    """What the repeat must match: every count. The expected area is a float sum, and only for display."""
    scores = {k: document[k] for k in SCORED}
    scores["runs"] = {name: {k: v for k, v in run.items() if k != "expected_burned_ha"}
                      for name, run in document["runs"].items()}
    return scores


def confirm_command(args: argparse.Namespace) -> None:
    check_frozen(args.registration)
    first, repeat = read_json(args.results), read_json(args.repeat)
    for document in (first, repeat):
        if document["registration"] != args.registration or document["pins"] != PINS:
            raise BacktestError("these results are not from this registration")
    for device in ("cuda", "cpu"):
        a, b = (d["provenance"][device] for d in (first, repeat))
        if a["set_id"] == b["set_id"] or a["build_id"] == b["build_id"]:
            raise BacktestError("the repeat is not a second set from another build")
    a, b = registered_scores(first), registered_scores(repeat)
    different = sorted(k for k in SCORED if a[k] != b[k])
    cpu_agrees = first["cpu_check"]["agrees"] and repeat["cpu_check"]["agrees"]
    first["repeat"] = {"identical_scores": not different, "different_fields": different,
                       "cpu_check": repeat["cpu_check"], "provenance": repeat["provenance"]}
    if different or not cpu_agrees:
        first["verdict"] = None
        first["status"] = "no verdict: " + ("the repeat differs" if different else "CPU and CUDA differ too much")
    else:
        runs = first["runs"]
        grades = {score: over_seeds(runs["primary"][score]["grade"],
                                    [runs[f"seed-{s}"][score]["grade"] for s in REPLICATE_SEEDS])
                  for score in ("timing", "shape")}
        first["verdict"] = {**grades, "overall": overall(**grades)}
        first["status"] = "final"
    write_json(args.results, first)
    print(first["status"], json.dumps(first["verdict"]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="build the engine from this checkout")
    build.add_argument("--build", type=Path, required=True, help="new directory for the build")
    run = commands.add_parser("run", help="run the pre-registered ensembles")
    run.add_argument("--build", type=Path, required=True, help="directory made by the build command")
    run.add_argument("--out", type=Path, required=True, help="empty output directory, under data/runs/")
    run.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    score = commands.add_parser("score", help="score a complete CUDA set, checked against the CPU")
    score.add_argument("--runs", type=Path, required=True)
    score.add_argument("--cpu-runs", type=Path, required=True)
    score.add_argument("--out", type=Path, required=True)
    confirm = commands.add_parser("confirm", help="compare with the repeat and write the verdict")
    confirm.add_argument("--results", type=Path, required=True)
    confirm.add_argument("--repeat", type=Path, required=True)
    for command in (build, run, score, confirm):
        command.add_argument("--registration", required=True, help="full hash of the commit that added the plan")
    args = parser.parse_args()
    try:
        {"build": build_command, "run": run_command, "score": score_command, "confirm": confirm_command}[args.command](args)
    except (BacktestError, OSError, ValueError, KeyError, StopIteration) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
