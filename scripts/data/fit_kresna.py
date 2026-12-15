# SPDX-License-Identifier: GPL-3.0-or-later
"""Fitted reconstruction of the Kresna 2017 fire (T-072). This is fitting, not validation.

The ignition cell, the wind direction, the wind speed and the number of steps are searched for
the combination whose thresholded burn probability overlaps the observed burned area best. The
data are looked at first and the settings are chosen to fit them, so a good score here says only
how well the model *can* reproduce the scar when it is helped; it does not show that the model
predicts fires (docs/model/validation.md, Part 3). The model and its config are not changed.

The fit is a record of model 0.3-provisional, so the default config is config/spread_model-0.3.yaml.
Its step range (100 to 1000 steps) assumes that model's 12 s step.

Two stages, both seeded:

1. Screening: `--screen-runs` random settings (ignition cell uniform over the burnable cells in
   and within `--buffer-m` of the observed scar, wind direction uniform, wind speed uniform,
   steps uniform), each with a small ensemble.
2. Final: the `--top` best settings of the screening, run again with the full ensemble and a
   different seed, so the reported score is not the maximum of noisy screening scores.

Every run is appended to `runs.jsonl` (also the worst). `summary.json` holds the counts, the engine
time, the best result and the spread. One command and one seed reproduce the search:

    python scripts/data/fit_kresna.py --engine sim/build/Release/wildfire-sim.exe \
        --out data/runs/fit-kresna --seed 2017 --device cuda
"""

import argparse
import json
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import rasterio

import compare_burned_area as cmp

THRESHOLDS = [0.3, 0.5, 0.7]
HEADLINE = 0.5
WIND_SPEED_MAX = 12.0  # m/s, below the contract limit of 30
STEPS_MIN, STEPS_MAX = 100, 1000  # the engine limit is 1000


def dilate_square(mask: np.ndarray, radius: int) -> np.ndarray:
    """Chebyshev dilation by `radius` cells (two separable passes, no scipy)."""
    out = mask.copy()
    for axis in (0, 1):
        acc = out.copy()
        for shift in range(1, radius + 1):
            for sign in (1, -1):
                rolled = np.roll(out, sign * shift, axis=axis)
                edge = [slice(None)] * 2
                edge[axis] = slice(0, shift) if sign == 1 else slice(-shift, None)
                rolled[tuple(edge)] = False  # no wrap-around
                acc |= rolled
        out = acc
    return out


def candidate_cells(fuel: np.ndarray, observed: np.ndarray, buffer_cells: int) -> np.ndarray:
    """Burnable cells in or within `buffer_cells` of the observed scar, as an (n, 2) array."""
    near = dilate_square(observed > 0, buffer_cells)
    rows, cols = np.nonzero(near & (fuel != 0))
    return np.stack([rows, cols], axis=1)


def sample_settings(rng: np.random.Generator, cells: np.ndarray, count: int) -> list[dict]:
    """`count` random settings. The same generator state gives the same list."""
    picks = rng.integers(0, len(cells), size=count)
    return [
        {
            "ignition": {"row": int(cells[i][0]), "col": int(cells[i][1])},
            "wind": {
                "speed_ms": round(float(rng.uniform(0.0, WIND_SPEED_MAX)), 1),
                "toward_deg": round(float(rng.uniform(0.0, 360.0)), 1),
            },
            "max_steps": int(rng.integers(STEPS_MIN, STEPS_MAX + 1)),
        }
        for i in picks
    ]


def rank_key(result: dict) -> tuple:
    """Higher headline score first, then the 0.3 score, then the lower run number."""
    scores = {t["threshold"]: t["jaccard"] for t in result["thresholds"]}
    return (-scores[HEADLINE], -scores[0.3], result["run"])


def run_engine(job: dict, ctx: dict) -> dict:
    request = {
        "schema_version": 1,
        "ignition": job["settings"]["ignition"],
        "wind": job["settings"]["wind"],
        "ensemble": {"size": job["ensemble"], "seed": job["seed"]},
        "max_steps": job["settings"]["max_steps"],
    }
    work = Path(tempfile.mkdtemp(prefix="fit-kresna-", dir=ctx["scratch"]))
    try:
        request_path = work / "request.json"
        request_path.write_text(json.dumps(request))
        out = work / "out"
        out.mkdir()
        started = time.monotonic()
        done = subprocess.run(
            [ctx["engine"], "run", "--config", ctx["config"], "--request", str(request_path),
             "--landscape", ctx["landscape"], "--out", str(out), "--device", ctx["device"]],
            capture_output=True, text=True,
        )
        wall_ms = int((time.monotonic() - started) * 1000)
        if done.returncode != 0:
            raise RuntimeError(f"engine exit {done.returncode}: {done.stdout.strip()[-300:]}")
        manifest = json.loads((out / "run_manifest.json").read_text())
        probability = cmp.read(str(out / "burn_probability.tif"))
        scored = cmp.compare(probability, ctx["observed"], THRESHOLDS)
        if job.get("keep"):
            shutil.copy(out / "burn_probability.tif", job["keep"])
        return {
            "run": job["run"], "stage": job["stage"], "settings": job["settings"],
            "ensemble": job["ensemble"], "seed": job["seed"], "device": manifest["device"],
            "engine_runtime_ms": manifest["runtime_ms"], "wall_ms": wall_ms,
            "expected_burned_ha": scored["expected_burned_ha"], "thresholds": scored["thresholds"],
        }
    finally:
        shutil.rmtree(work, ignore_errors=True)


def run_all(jobs: list[dict], ctx: dict, log) -> list[dict]:
    results = []
    with ThreadPoolExecutor(max_workers=ctx["workers"]) as pool:
        for result in pool.map(lambda job: run_engine(job, ctx), jobs):
            log.write(json.dumps(result) + "\n")
            log.flush()
            results.append(result)
    return results


def headline(result: dict) -> float:
    return next(t["jaccard"] for t in result["thresholds"] if t["threshold"] == HEADLINE)


def spread(values: list[float]) -> dict:
    ordered = sorted(values)
    return {"n": len(ordered), "min": ordered[0], "median": round(statistics.median(ordered), 4),
            "max": ordered[-1]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--engine", required=True)
    parser.add_argument("--config", default="config/spread_model-0.3.yaml")
    parser.add_argument("--landscape", default="data/landscapes/kresna")
    parser.add_argument("--observed", default="data/landscapes/kresna/observed_burned_2017.tif")
    parser.add_argument("--out", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cuda")
    parser.add_argument("--screen-runs", type=int, default=400)
    parser.add_argument("--screen-ensemble", type=int, default=50)
    parser.add_argument("--top", type=int, default=12)
    parser.add_argument("--final-ensemble", type=int, default=500)
    parser.add_argument("--buffer-m", type=float, default=1500.0)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=False)
    observed = cmp.read(args.observed)
    with rasterio.open(Path(args.landscape) / "fuel.tif") as raster:
        fuel = raster.read(1)
        cell_m = abs(raster.transform.a)
    cells = candidate_cells(fuel, observed.values, int(round(args.buffer_m / cell_m)))
    rng = np.random.default_rng(args.seed)
    settings = sample_settings(rng, cells, args.screen_runs)
    seeds = rng.integers(1, 2**31, size=args.screen_runs + 1)
    final_seed = int(seeds[-1])

    scratch = out / "scratch"
    scratch.mkdir()
    ctx = {"engine": args.engine, "config": args.config, "landscape": args.landscape,
           "device": args.device, "observed": observed, "workers": args.workers,
           "scratch": str(scratch)}
    started = time.monotonic()
    with open(out / "runs.jsonl", "w") as log:
        screen_jobs = [
            {"run": i, "stage": "screen", "settings": s, "ensemble": args.screen_ensemble,
             "seed": int(seeds[i])}
            for i, s in enumerate(settings)
        ]
        screened = run_all(screen_jobs, ctx, log)
        best = sorted(screened, key=rank_key)[: args.top]
        final_jobs = [
            {"run": args.screen_runs + n, "stage": "final", "settings": r["settings"],
             "ensemble": args.final_ensemble, "seed": final_seed, "from_screen_run": r["run"],
             "keep": str(out / f"final-{n:02d}-burn_probability.tif")}
            for n, r in enumerate(best)
        ]
        finals = run_all(final_jobs, ctx, log)
    shutil.rmtree(scratch, ignore_errors=True)

    winner = sorted(finals, key=rank_key)[0]
    everything = screened + finals
    summary = {
        "seed": args.seed, "final_seed": final_seed, "device_requested": args.device,
        "devices_used": sorted({r["device"] for r in everything}),
        "runs": {"screen": len(screened), "final": len(finals), "total": len(everything)},
        "screen_ensemble": args.screen_ensemble, "final_ensemble": args.final_ensemble,
        "ignition_candidates": int(len(cells)), "buffer_m": args.buffer_m,
        "engine_time_s": round(sum(r["engine_runtime_ms"] for r in everything) / 1000, 1),
        "wall_time_s": round(time.monotonic() - started, 1),
        "observed_ha": cmp.compare(observed, observed, [HEADLINE])["observed_ha"],
        "screen_jaccard_at_0.5": spread([headline(r) for r in screened]),
        "final_jaccard_at_0.5": spread([headline(r) for r in finals]),
        "screen_score_of_the_finalists": spread([headline(r) for r in best]),
        "best": winner,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: summary[k] for k in ("runs", "engine_time_s", "wall_time_s")}))
    print("best Jaccard at 0.5:", headline(winner), json.dumps(winner["settings"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
