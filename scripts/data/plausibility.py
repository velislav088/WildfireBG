# SPDX-License-Identifier: GPL-3.0-or-later
"""Model plausibility check (T-040): simulated rate of spread against a published grassland model.

    python scripts/data/plausibility.py --engine sim/build/Release/wildfire-sim.exe \
        --config config/spread_model.yaml [--out docs/model/plausibility-results.json]

For each fuel class that spreads, on a flat, uniform 301 x 301 landscape of 30 m cells, with the
ignition at the centre and wind toward the east, it runs the CPU reference engine (200 members,
seed 42) for 40 and 80 steps and measures the median front: the farthest cell east of the ignition,
within three rows of the wind axis, whose burn probability is at least 0.5. The rate of spread is
(front at 80 steps - front at 40 steps) / 40 steps, in cells per step, then metres per step. It reads
nothing from the config but the file path, and changes nothing.

A step has no calibrated duration (docs/model/spread-model.md). Metres per step are therefore not a
speed. The script reports (a) the speed under the configured step duration (`time_step_s` in schema 1,
`step_s_per_m` x 30 m in schema 2) and (b) the step duration
each published rate would imply: if one duration does not fit all wind speeds, the model's speeds are
not those of the published model.

Published model used: Cheney, Gould and Catchpole (1998), head fire in natural (undisturbed)
Australian grassland, as coded on the CSIRO model page (see docs/model/plausibility.md for the source
and conditions), including the Cruz et al. (2015) curing factor used by that implementation.
Needs numpy and PyYAML.
"""

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geotiff_subset  # noqa: E402

SIZE, CELL_M, EPSG = 301, 30.0, 32634
MEMBERS, SEED = 200, 42
WINDS_MS = [0.0, 3.0, 6.0, 12.0]
STEPS = (40, 80)
BAND = 3  # rows each side of the wind axis
THRESHOLD = 0.5
FUELS = {1: "grass", 2: "shrub", 3: "forest", 4: "cropland_low"}

# Published grassland conditions (assumed for the comparison; see plausibility.md).
TEMPERATURE_C, RELATIVE_HUMIDITY, CURING = 30.0, 30.0, 100.0


def cheney_head_fire_m_per_min(wind_ms: float) -> float:
    """CSIRO's Cheney (1998) spread + Cruz (2015) curing, natural pasture, 10 m open wind."""
    u = wind_ms * 3.6
    moisture = 9.58 - 0.205 * TEMPERATURE_C + 0.138 * RELATIVE_HUMIDITY  # dead fuel moisture, %
    phi_m = math.exp(-0.108 * moisture) if moisture <= 12 else (0.684 - 0.0342 * moisture)
    phi_c = 1.036 / (1 + 103.989 * math.exp(-0.0996 * (CURING - 20))) if CURING >= 20 else 0.0
    base = 0.054 + 0.269 * u if u < 5 else 1.4 + 0.838 * (u - 5) ** 0.844
    return base * phi_m * phi_c * 1000 / 60  # km/h -> m/min


def write_landscape(directory: Path, fuel_code: int) -> None:
    directory.mkdir(parents=True)
    origin = (500000.0, 4600000.0)
    arrays = {
        "elevation.tif": np.zeros((SIZE, SIZE), dtype=np.float32),
        "fuel.tif": np.full((SIZE, SIZE), fuel_code, dtype=np.uint8),
    }
    for name, array in arrays.items():
        (directory / name).write_bytes(geotiff_subset.geotiff_bytes(array, CELL_M, *origin, EPSG))
    manifest = {"schema_version": 1, "name": directory.name, "crs": f"EPSG:{EPSG}", "cell_size_m": CELL_M,
                "rows": SIZE, "cols": SIZE, "sources": ["synthetic"], "checksums": {}}
    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


def front_cells(engine: str, config: str, landscape: Path, wind: float, steps: int, work: Path) -> int | None:
    import rasterio

    centre = SIZE // 2
    request = {"schema_version": 1, "ignition": {"row": centre, "col": centre},
               "wind": {"speed_ms": wind, "toward_deg": 90.0},
               "ensemble": {"size": MEMBERS, "seed": SEED}, "max_steps": steps}
    work.mkdir(parents=True)
    (work / "request.json").write_text(json.dumps(request), encoding="utf-8")
    out = work / "out"
    out.mkdir()
    done = subprocess.run([engine, "run", "--config", config, "--request", str(work / "request.json"),
                           "--landscape", str(landscape), "--out", str(out), "--device", "cpu", "--no-verify"],
                          capture_output=True, text=True)
    if done.returncode != 0:
        raise RuntimeError(done.stdout + done.stderr)
    with rasterio.open(out / "burn_probability.tif") as raster:
        p = raster.read(1)
    band = p[centre - BAND : centre + BAND + 1, centre + 1 :]
    hit = np.nonzero((band >= THRESHOLD).any(axis=0))[0]
    return int(hit.max()) + 1 if hit.size else None


def step_s(config: dict) -> float:
    """The duration of one step on the 30 m grid, as the engine computes it for the manifest."""
    return config["step_s_per_m"] * CELL_M if config["schema_version"] == 2 else config["time_step_s"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--engine", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--out")
    args = parser.parse_args()
    args.engine = str(Path(args.engine).resolve())
    args.config = str(Path(args.config).resolve())
    time_step_s = step_s(yaml.safe_load(Path(args.config).read_text()))
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for code, name in FUELS.items():
            landscape = root / f"flat-{name}"
            write_landscape(landscape, code)
            for wind in WINDS_MS:
                fronts = [front_cells(args.engine, args.config, landscape, wind, s, root / f"{name}-{wind}-{s}")
                          for s in STEPS]
                row = {"fuel": name, "wind_ms": wind, "front_cells": fronts}
                if None not in fronts:
                    cells_per_step = (fronts[1] - fronts[0]) / (STEPS[1] - STEPS[0])
                    row["cells_per_step"] = round(cells_per_step, 3)
                    row["m_per_step"] = round(cells_per_step * CELL_M, 2)
                    row["m_per_min_at_time_step_s"] = round(cells_per_step * CELL_M * 60 / time_step_s, 2)
                    if name == "grass":
                        published = cheney_head_fire_m_per_min(wind)
                        row["published_m_per_min"] = round(published, 1)
                        if cells_per_step > 0:
                            # step duration (s) at which simulated m/step equals the published speed
                            row["implied_step_s"] = round(cells_per_step * CELL_M / published * 60, 1)
                results.append(row)
                print(json.dumps(row), flush=True)
    if args.out:
        Path(args.out).write_text(json.dumps({"time_step_s": time_step_s, "members": MEMBERS, "seed": SEED,
                                              "size": SIZE, "threshold": THRESHOLD, "rows": results}, indent=1) + "\n",
                                  encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
