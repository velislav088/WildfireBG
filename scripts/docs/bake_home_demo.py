# SPDX-License-Identifier: GPL-3.0-or-later
"""Bake the home page's demo (WIL-199): one run of the live model, replayed on the Kresna relief.

The run is made with config/spread_model.yaml (0.4-calibrated): grass above the gorge at row 148,
column 346, 6 m/s toward 225 degrees, 3 hours (1,800 steps of 6 s on 30 m cells), seed 42, 500
members. /kresna keeps its own bake, the 0.3 back-test run (scripts/docs/bake_web_terrain.py).

Outputs, both committed: the terrain folder (see bake_web_terrain.py for the files) and the still
that the page shows before the relief loads. The bake stops if the burned area would mislead.

    python scripts/docs/bake_home_demo.py --engine sim/build/Release/wildfire-sim.exe \
        --landscape data/landscapes/kresna --out web/public/terrain/kresna-demo \
        --poster web/src/assets/home-result.png
"""

import argparse
import json
import math
import tempfile
from pathlib import Path

import numpy as np
import rasterio
import yaml
from PIL import Image

import bake_web_terrain
from bake_deck_data import run_ensemble

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config/spread_model.yaml"
DEMO = {"ignition": {"row": 148, "col": 346}, "wind": {"speed_ms": 6.0, "toward_deg": 225.0}, "horizon_min": 180}
SEED, SIZE = 42, 500
# 1,800 steps * 10 + 1 fits in the 16 bits of arrival.png; the default scale of 100 does not.
ARRIVAL_SCALE = 10
AREA_HA = (20, 2000)
# The stops of web/src/map/colorRamp.ts (viridis); a test keeps the two equal.
RAMP = [(68, 1, 84), (59, 82, 139), (33, 145, 140), (94, 201, 98), (253, 231, 37)]
EMBER, PAPER = (201, 68, 26), (255, 255, 255)
MARGIN = 12


def demo_request(cell_size_m: float, config: dict) -> dict:
    """The engine request (schema 2). The step is step_s_per_m * cell size, so the cap follows the grid."""
    step_s = config["step_s_per_m"] * cell_size_m
    return {
        "schema_version": 2,
        "ignition": DEMO["ignition"],
        "wind": DEMO["wind"],
        "max_steps": math.ceil(DEMO["horizon_min"] * 60 / step_s - 1e-9),
    }


def require_area(burned: dict) -> None:
    """Stop on a demo that shows nothing, fills the tile, or has no spread between members."""
    low, high = AREA_HA
    if not (low <= burned["p50"] <= high and burned["any"] > burned["p50"]):
        raise SystemExit(f"area gate failed: p50 {burned['p50']:.2f} ha (needs {low} to {high}), "
                         f"any {burned['any']:.2f} ha (needs more than p50)")


def colour(probability: np.ndarray) -> np.ndarray:
    """The app's colour ramp as RGBA; a cell no member burned is transparent."""
    stops = np.array(RAMP, np.float64)
    position = np.clip(probability, 0, 1) * (len(stops) - 1)
    index = np.minimum(position.astype(int), len(stops) - 2)
    fraction = (position - index)[..., None]
    rgb = np.floor(stops[index] + (stops[index + 1] - stops[index]) * fraction + 0.5)
    alpha = np.where(probability > 0, 255, 0)[..., None]
    return np.concatenate([rgb * (alpha > 0), alpha], axis=-1).astype(np.uint8)


def write_poster(probability: np.ndarray, path: Path) -> None:
    """The still: the burned cells and a small margin, with the ignition as an ember dot."""
    rgba = colour(probability)
    row, col = DEMO["ignition"]["row"], DEMO["ignition"]["col"]
    rows, cols = np.ogrid[: probability.shape[0], : probability.shape[1]]
    distance = np.hypot(rows - row, cols - col)
    rgba[distance <= 3.5] = (*PAPER, 255)
    rgba[distance <= 2.5] = (*EMBER, 255)
    r, c = np.nonzero(rgba[..., 3])
    top, left = max(0, r.min() - MARGIN), max(0, c.min() - MARGIN)
    Image.fromarray(rgba[top : r.max() + MARGIN + 1, left : c.max() + MARGIN + 1]).save(path, optimize=True)


def bake_demo(engine: Path, landscape: Path, out: Path, poster: Path, config: Path = CONFIG) -> dict:
    manifest = json.loads((landscape / "manifest.json").read_text(encoding="utf-8"))
    model = yaml.safe_load(config.read_text(encoding="utf-8"))
    request = demo_request(manifest["cell_size_m"], model)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        with rasterio.open(landscape / "elevation.tif") as f:
            f.read(1).astype("<f4").tofile(work / "elevation.f32")
        with rasterio.open(landscape / "fuel.tif") as f:
            f.read(1).astype(np.uint8).tofile(work / "fuel.u8")
        counts, info = run_ensemble(engine, landscape, request, SEED, SIZE, work, config=config,
                                    cli_max_steps=request["max_steps"])
        counts.astype("<u2").tofile(work / "demo_counts.u16")
        info["arrival"].astype("<f4").tofile(work / "demo_arrival.f32")
        meta = {
            "source": "scripts/docs/bake_home_demo.py",
            "rows": manifest["rows"], "cols": manifest["cols"], "cell_size_m": manifest["cell_size_m"],
            "bounds_utm": manifest["bounds"]["utm"], "ignition": DEMO["ignition"], "wind": DEMO["wind"],
            "demo": {"seed": SEED, "size": SIZE, "max_steps": request["max_steps"],
                     "horizon_min": DEMO["horizon_min"], "time_step_s": info["time_step_s"],
                     "model_version": info["model_version"], "device": info["device"],
                     "runtime_ms": info["runtime_ms"]},
            "fuel": {str(code): {"name": f["name"], "burn_steps": f["burn_steps"]}
                     for code, f in model["fuel_classes"].items()},
            "scar": {"area_ha": None, "rings": []},  # the home page draws no observed fire
        }
        (work / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
        # Bake beside the inputs first: a run that fails the gate must not replace the committed files.
        result = bake_web_terrain.bake(work, work / "baked", arrival_scale=ARRIVAL_SCALE)
        require_area(result["burned_ha_exact"])
        out.mkdir(parents=True, exist_ok=True)
        for file in (work / "baked").iterdir():
            (out / file.name).write_bytes(file.read_bytes())
    write_poster(counts / SIZE, poster)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--engine", type=Path, default=ROOT / "sim/build/Release/wildfire-sim.exe")
    parser.add_argument("--landscape", type=Path, default=ROOT / "data/landscapes/kresna")
    parser.add_argument("--out", type=Path, default=ROOT / "web/public/terrain/kresna-demo")
    parser.add_argument("--poster", type=Path, default=ROOT / "web/src/assets/home-result.png")
    args = parser.parse_args()
    meta = bake_demo(args.engine, args.landscape, args.out, args.poster)
    total = sum(f.stat().st_size for f in args.out.iterdir())
    print(json.dumps({"burned_ha": meta["burned_ha"], "demo": meta["demo"], "folder_kib": round(total / 1024),
                      "poster_kib": round(args.poster.stat().st_size / 1024)}))


if __name__ == "__main__":
    main()
