#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run and score the Kresna back-test v2 exactly as pre-registered (A2, ADR-0029 items 18 to 20).

  python scripts/data/backtest_v2.py run --engine <wildfire-sim> --out data/runs/backtest-v2
  python scripts/data/backtest_v2.py score --runs data/runs/backtest-v2 \
      --out docs/model/backtest-v2-results.json

The protocol is docs/model/backtest-v2-plan.md. This file is its executable form: the run list, the
scores, the references and the pass and fail thresholds below are frozen with it.

`run` refuses to start unless the plan, this script, the scoring helpers, the inputs manifest and the
config are identical to origin/main, so no run can happen before the protocol is merged. Both
commands refuse inputs whose SHA-256 differs from the pins.

Each run needs its state at 12 overpasses, and the engine gives at most 6 horizons per call, so a
run is two engine calls that differ only in `horizons_min`. The final rasters of the two calls must
be byte-identical, which shows that they are the same ensemble.

Needs numpy and rasterio (scripts/data/requirements.txt).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import backtest_v2_inputs as bi
import compare_burned_area as cba
import fetch_overpasses
import numpy as np

REPO = bi.REPO
MEMBERS = 500  # as back-test v1
PRIMARY_SEED = 42
REPLICATE_SEEDS = (43, 44)
FIRST_IGNITION_SEED = 101
MAX_HORIZONS = 6  # per engine call (docs/engine-interface.md)
HEADLINE = 0.5
THRESHOLDS = (0.3, 0.5, 0.7)

# Pass and fail thresholds (docs/model/backtest-v2-plan.md, "Pass and fail").
TIMING_PASS, TIMING_FAIL, TIMING_MARGIN = 0.50, 0.25, 0.10
SHAPE_PASS, SHAPE_FAIL = 0.30, 0.15

OBSERVED = REPO / "data/landscapes/kresna/observed_burned_2017.tif"
CONFIG = REPO / "config/spread_model.yaml"
PINS = {
    "config": "d0ee30f1f8bfcf4f04001619d0e385b133471e3faa60dc0ecc2fdcea0f71273d",
    "inputs": "c243aead96b9597c86db82cae6d310e12c66bfc2ef88f8d09a74969ffa3ddfe6",
    "observed": "913303315b35097d36a8584563c95a2b11847057f1f4977942401657fe6058a2",
    "postfire": "ca2ce0773548b663947bacf7f185331c751be72e9f16e549aff20877d1326eeb",
}
FROZEN = (
    "docs/model/backtest-v2-plan.md",
    "scripts/data/backtest_v2.py",
    "scripts/data/backtest_v2_inputs.py",
    "scripts/data/compare_burned_area.py",
    "scripts/data/fetch_overpasses.py",
    "data/landscapes/kresna/backtest-v2-inputs.json",
    "config/spread_model.yaml",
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
    """The `cells` cells nearest (row, col); ties take the lowest row, then the lowest column."""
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
    rate, static = hits / detections, static_hits / detections
    if rate < TIMING_FAIL or hits <= static_hits:
        return "fail"
    if rate >= TIMING_PASS and rate - static >= TIMING_MARGIN and hits > disc_hits:
        return "pass"
    return "inconclusive"


def grade_shape(jaccard: float, static_jaccard: float, disc_jaccard: float) -> str:
    if jaccard < SHAPE_FAIL or jaccard <= static_jaccard:
        return "fail"
    if jaccard >= SHAPE_PASS and jaccard > disc_jaccard:
        return "pass"
    return "inconclusive"


def overall(timing: str, shape: str) -> str:
    if "fail" in (timing, shape):
        return "fail"
    return "pass" if timing == shape == "pass" else "inconclusive"


def verdict(primary: str, replicates: list[str]) -> str:
    """The primary run decides, unless another seed gives another grade."""
    return primary if all(r == primary for r in replicates) else "inconclusive"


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
        if source["id"] in ("D8", "D9", "D5") and bi.sha256_file(path) != source["sha256"]:
            raise BacktestError(f"{source['file']} is not the pre-registered file")


def load_inputs() -> dict:
    check_pin("inputs", bi.DEFAULTS["out"])
    inputs = json.loads(bi.DEFAULTS["out"].read_text(encoding="utf-8"))
    check_inputs(inputs)
    return inputs


def check_frozen() -> str:
    """The commit of origin/main, after checking that the protocol files are identical to it."""
    def git(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=False)

    for path in FROZEN:
        if git("cat-file", "-e", f"origin/main:{path}").returncode != 0:
            raise BacktestError(f"{path} is not on origin/main: merge the protocol before any run")
    if git("diff", "--quiet", "origin/main", "--", *FROZEN).returncode != 0:
        raise BacktestError("a protocol file differs from origin/main")
    return git("rev-parse", "origin/main").stdout.strip()


def call_engine(engine: Path, config: Path, landscape: Path, request: dict, out: Path, device: str) -> None:
    out.mkdir(parents=True)
    request_path = out.with_suffix(".request.json")
    request_path.write_text(json.dumps(request, indent=1) + "\n", encoding="utf-8", newline="\n")
    done = subprocess.run([str(engine), "run", "--config", str(config), "--request", str(request_path),
                           "--landscape", str(landscape), "--out", str(out), "--device", device,
                           "--max-steps", str(bi.MAX_STEPS)], capture_output=True, text=True,
                          check=False)
    if done.returncode != 0:
        raise BacktestError(f"{out.name}: engine exit {done.returncode}: {done.stdout.strip()[-300:]}")


def run_command(args: argparse.Namespace) -> None:
    commit = check_frozen()
    inputs = load_inputs()
    check_pin("config", CONFIG)
    minutes = pass_minutes(inputs)
    args.out.mkdir(parents=True, exist_ok=True)
    if any(args.out.iterdir()):
        raise BacktestError(f"{args.out} is not empty")
    print(f"protocol frozen at origin/main {commit}")
    for run in run_list(inputs):
        if args.only and run.name not in args.only:
            continue
        parts = []
        for k, request in enumerate(requests(run, minutes)):
            part = args.out / run.name / f"part{k + 1}"
            call_engine(args.engine, CONFIG, bi.DEFAULTS[run.landscape], request, part, args.device)
            parts.append(part)
        finals = {(p / "burn_probability.tif").read_bytes() for p in parts}
        if len(finals) != 1:
            raise BacktestError(f"{run.name}: the two calls did not give the same final raster")
        manifest = json.loads((parts[0] / "run_manifest.json").read_text(encoding="utf-8"))
        print(f"{run.name}: done, {manifest['device']}, {manifest['runtime_ms']} ms per call", flush=True)


def load_state(run_dir: Path, minutes: list[int]) -> tuple[dict[int, np.ndarray], cba.Grid, dict]:
    """Burn probability at every overpass, the 48-hour raster and the engine manifest."""
    state = {}
    for k, i in enumerate(range(0, len(minutes), MAX_HORIZONS)):
        for m in minutes[i:i + MAX_HORIZONS]:
            state[m] = cba.read(str(run_dir / f"part{k + 1}" / f"burn_probability_{m}min.tif")).values
    manifest = json.loads((run_dir / "part1" / "run_manifest.json").read_text(encoding="utf-8"))
    if manifest["config_sha256"] != PINS["config"]:
        raise BacktestError(f"{run_dir.name} was not run with the pre-registered config")
    return state, cba.read(str(run_dir / "part1" / "burn_probability.tif")), manifest


# ---- Scoring ---------------------------------------------------------------------------------------


def scored_passes(inputs: dict, grid: bi.Grid) -> tuple[list[Pass], list[dict]]:
    """The passes after time zero with this fire's detections, and what is known of each."""
    t0 = dt.datetime.strptime(inputs["time_zero"]["utc"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.UTC)
    end = t0 + dt.timedelta(minutes=bi.RUN_MIN)
    scar = bi.load_scar(bi.DEFAULTS["scar"])
    overpasses = fetch_overpasses.group_passes(fetch_overpasses.load(bi.DEFAULTS["overpasses"]))
    detections = [d for d in bi.load_detections(bi.DEFAULTS["firms"]) if t0 < d.time <= end]
    passes, info = [], []
    for group in bi.group_detection_passes(detections):
        fire = [d for d in group if bi.distance_to_scar(d.rect, scar) <= bi.BUFFER_M]
        if not fire:
            continue
        first = min(d.time for d in fire)
        gaps = []
        for d in fire:
            lat, lon = float(d.row["latitude"]), float(d.row["longitude"])
            previous = fetch_overpasses.previous_pass(overpasses, lat, lon, d.time, d.platform)
            if previous is not None:
                gaps.append(fetch_overpasses.gap_minutes(previous, d.time, lat, lon))
        passes.append(Pass(bi.minutes_after(t0, first), [bi.footprint_block(d.rect, grid) for d in fire]))
        info.append({"platform": group[0].platform, "utc": first.strftime("%Y-%m-%dT%H:%MZ"),
                     "minutes_after_t0": passes[-1].minutes, "detections": len(fire),
                     "gap_to_previous_overpass_min": [round(min(gaps)), round(max(gaps))] if gaps else None})
    if [p.minutes for p in passes] != pass_minutes(inputs):
        raise BacktestError("the scored passes differ from the inputs manifest")
    return passes, info


def score_state(state: dict[int, np.ndarray], final: np.ndarray, observed: cba.Grid, passes: list[Pass],
                static: np.ndarray, centre: tuple[int, int]) -> dict:
    """Every score of one run, with the scores of the two references beside it."""
    shape = observed.values.shape
    truth = observed.values > 0
    total = sum(len(p.blocks) for p in passes)
    hits = pass_hits(passes, state)
    static_hits = pass_hits(passes, {p.minutes: static for p in passes})
    discs = {p.minutes: disc(shape, *centre, int((state[p.minutes] >= HEADLINE).sum())) for p in passes}
    disc_hits = pass_hits(passes, discs)
    burned = final >= HEADLINE
    jaccard = cba.jaccard(burned, truth)
    static_jaccard = cba.jaccard(static, truth)
    disc_jaccard = cba.jaccard(disc(shape, *centre, int(burned.sum())), truth)
    timing = grade_timing(sum(hits), sum(static_hits), sum(disc_hits), total)
    shape_grade = grade_shape(jaccard, static_jaccard, disc_jaccard)
    seen = static | static_area(shape, [b for p in passes for b in p.blocks])
    ha = observed.cell_ha
    return {
        "timing": {"hits": sum(hits), "detections": total, "rate": round(sum(hits) / total, 4),
                   "static_rate": round(sum(static_hits) / total, 4), "disc_rate": round(sum(disc_hits) / total, 4),
                   "hits_per_pass": hits, "static_hits_per_pass": static_hits, "disc_hits_per_pass": disc_hits,
                   "area_ha_per_pass": [round(float((state[p.minutes] >= HEADLINE).sum() * ha), 1) for p in passes],
                   "grade": timing},
        "shape": {"jaccard": {f"{t:g}": round(cba.jaccard(final >= t, truth), 4) for t in THRESHOLDS},
                  "area_ha": {f"{t:g}": round(float((final >= t).sum() * ha), 1) for t in THRESHOLDS},
                  "static_jaccard": round(static_jaccard, 4), "disc_jaccard": round(disc_jaccard, 4),
                  "grade": shape_grade},
        "expected_burned_ha": round(float(final.astype(np.float64).sum() * ha), 1),
        "area_outside_every_footprint_ha": round(float((burned & ~seen).sum() * ha), 1),
        "grade": overall(timing, shape_grade),
    }


def score_command(args: argparse.Namespace) -> None:
    inputs = load_inputs()
    grid = bi.load_grid(bi.DEFAULTS["prefire"])
    observed = cba.read(str(OBSERVED))
    passes, info = scored_passes(inputs, grid)
    minutes = [p.minutes for p in passes]
    cells = [d["footprint_cells"] for d in inputs["ignition"]["detections"]]
    static = static_area(observed.values.shape, [bi.Block(*c["rows"], *c["cols"]) for c in cells])
    results, ignition_states, provenance = {}, [], {}
    for run in run_list(inputs):
        state, final, manifest = load_state(args.runs / run.name, minutes)
        cba.check_same_grid(final, observed)
        results[run.name] = {"role": run.role, "ignition": [run.row, run.col], "seed": run.seed,
                             "members": manifest["ensemble_completed"], "landscape": run.landscape,
                             **score_state(state, final.values, observed, passes, static, (run.row, run.col))}
        provenance[run.name] = {k: manifest[k] for k in ("engine_version", "engine_commit", "model_version",
                                                         "device", "landscape_sha256")}
        if run.role == "ignition":
            ignition_states.append((state, final.values))
    primary = inputs["ignition"]["primary_cell"]
    all_starts = {m: combined([s[m] for s, _ in ignition_states]) for m in minutes}
    results["all-ten-starts"] = {
        "role": "combined", "note": "1 - product of (1 - p) over the ten ignition runs; reported, not graded",
        **score_state(all_starts, combined([f for _, f in ignition_states]), observed, passes, static,
                      (primary["row"], primary["col"]))}
    document = {
        "schema_version": 1,
        "plan": "docs/model/backtest-v2-plan.md",
        "pins": PINS,
        "observed_ha": round(float((observed.values > 0).sum() * observed.cell_ha), 1),
        "static_area_ha": round(float(static.sum() * observed.cell_ha), 1),
        "passes": info,
        "verdict": {
            "timing": verdict(results["primary"]["timing"]["grade"],
                              [results[f"seed-{s}"]["timing"]["grade"] for s in REPLICATE_SEEDS]),
            "shape": verdict(results["primary"]["shape"]["grade"],
                             [results[f"seed-{s}"]["shape"]["grade"] for s in REPLICATE_SEEDS]),
            "overall": verdict(results["primary"]["grade"], [results[f"seed-{s}"]["grade"] for s in REPLICATE_SEEDS]),
        },
        "runs": results,
        "provenance": provenance,
    }
    args.out.write_text(json.dumps(document, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(document["verdict"]))
    for name, r in results.items():
        print(f"{name}: timing {r['timing']['hits']}/{r['timing']['detections']}, "
              f"Jaccard {r['shape']['jaccard']['0.5']}, {r['shape']['area_ha']['0.5']} ha, {r['grade']}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="run the pre-registered ensembles")
    run.add_argument("--engine", type=Path, required=True, help="wildfire-sim built from main")
    run.add_argument("--out", type=Path, required=True, help="empty output directory, under data/runs/")
    run.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    run.add_argument("--only", nargs="*", help="run names, for the CPU check of the primary run")
    score = commands.add_parser("score", help="score a complete set of runs")
    score.add_argument("--runs", type=Path, required=True)
    score.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        run_command(args) if args.command == "run" else score_command(args)
    except (BacktestError, OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
