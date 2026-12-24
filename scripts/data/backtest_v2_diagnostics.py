# SPDX-License-Identifier: GPL-3.0-or-later
"""Second calculation and post-hoc diagnostics of the Kresna back-test v2 (docs/model/validation.md, Part 4).

It does not import the scorer (`backtest_v2.py`): the footprints, hits and Jaccard indices are computed here
again from the raw FIRMS rows and the rasters. The distances and fuel shares explain the misses. They were
added after the scores were known, and no run was changed because of them.

    python scripts/data/backtest_v2_diagnostics.py --runs data/runs/backtest-v2/cuda
"""

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import transform

REPO = Path(__file__).resolve().parents[2]
TIME_ZERO = dt.datetime(2017, 8, 24, 10, 51)
WINDOW_MIN = 2880
IGNITION = (194, 337)
# The detections of the plan, section "Input files". Other files are refused.
DETECTION_FILES = {"VIIRS_SNPP_SP.csv": "b99f904ac211cb2341b9620edd873cb46026769f8dc45f84a983145dc42b0e30",
                   "MODIS_SP.csv": "193a67fa67d236199e95980f718c0de35002c5b4e5d3d12d5f752cb191614ac5"}
FUEL_NAMES = {0: "non_burnable", 1: "grass", 2: "shrub", 3: "forest", 4: "cropland_low"}
FOREST = 3


def footprint(row: float, col: float, scan_cells: float, track_cells: float, shape: tuple[int, int]) -> tuple[slice, slice]:
    """The cells that overlap a rectangle centred on (row, col), in cell units, cut at the edge of the grid."""
    top, bottom = max(0, math.floor(row - track_cells / 2)), min(shape[0], math.ceil(row + track_cells / 2))
    left, right = max(0, math.floor(col - scan_cells / 2)), min(shape[1], math.ceil(col + scan_cells / 2))
    return slice(top, bottom), slice(left, right)


def jaccard(a: np.ndarray, b: np.ndarray) -> float:
    return float((a & b).sum() / (a | b).sum())


def shares(fuel: np.ndarray, where: np.ndarray) -> dict[str, float]:
    """Percent of the selected cells in each fuel class."""
    return {name: round(100 * float((fuel[where] == code).mean()), 1) for code, name in FUEL_NAMES.items()}


def read(path: Path) -> np.ndarray:
    with rasterio.open(path) as source:
        return source.read(1)


def pinned_rows(folder: Path, files: dict[str, str]) -> list[dict[str, str]]:
    """The rows of the detection files, after a check of their SHA-256."""
    rows: list[dict[str, str]] = []
    for name, sha256 in files.items():
        data = (folder / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != sha256:
            raise ValueError(f"{name} is not the file of the plan")
        rows += csv.DictReader(io.StringIO(data.decode("utf-8")))
    return rows


def detections(rows: list[dict[str, str]], grid: rasterio.DatasetReader) -> dict[int, list[tuple[slice, slice]]]:
    """Footprints by minute after time zero, for detections with their centre in the tile."""
    found: dict[int, list[tuple[slice, slice]]] = {}
    for r in rows:
        when = dt.datetime.strptime(r["acq_date"] + r["acq_time"].zfill(4), "%Y-%m-%d%H%M")
        minute = round((when - TIME_ZERO).total_seconds() / 60)
        x, y = transform("EPSG:4326", grid.crs, [float(r["longitude"])], [float(r["latitude"])])
        col, row = ~grid.transform * (x[0], y[0])
        if 0 <= minute <= WINDOW_MIN and 0 <= row < grid.height and 0 <= col < grid.width:
            size = (1000 * float(r["scan"]) / grid.transform.a, -1000 * float(r["track"]) / grid.transform.e)
            found.setdefault(minute, []).append(footprint(row, col, *size, (grid.height, grid.width)))
    return found


def split_time_zero(seen: dict[int, list], raster_minutes: set[int]) -> tuple[list, dict[int, list]]:
    """The time-zero detections and the later ones. Every later minute must be an overpass that the runs wrote.

    This script groups by minute, not by overpass. That is only right while each overpass has one timestamp in the
    tile, so any other input is refused, such as a second timestamp of the time-zero overpass.
    """
    if set(seen) != {0} | raster_minutes:
        raise ValueError(f"detections at minutes {sorted(seen)}, rasters at {sorted(raster_minutes)}: not one timestamp per overpass")
    return seen[0], {m: cells for m, cells in seen.items() if m != 0}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--runs", type=Path, required=True, help="a complete CUDA set")
    args = parser.parse_args()
    kresna = REPO / "data/landscapes/kresna"
    with rasterio.open(kresna / "observed_burned_2017.tif") as grid:
        scar = grid.read(1) > 0
        cell_km = grid.transform.a / 1000
        seen = detections(pinned_rows(REPO / "data/raw/firms/kresna-2017", DETECTION_FILES), grid)
    primary = {int(re.search(r"_(\d+)min", p.name).group(1)): read(p) >= 0.5
               for p in args.runs.glob("primary/part*/burn_probability_*min.tif")}
    start, seen = split_time_zero(seen, set(primary))
    first = np.zeros(scar.shape, bool)
    for cells in start:
        first[cells] = True
    final = {run: read(args.runs / run / "part2/burn_probability.tif") >= 0.5 for run in ("primary", "calm", "fuels-2019")}
    fuels = {"2016": read(REPO / "data/cache/backtest-v2/kresna-prefire-2016/fuel.tif"), "2019": read(kresna / "fuel.tif")}
    rows, cols = np.indices(scar.shape)
    km = np.hypot(rows - IGNITION[0], cols - IGNITION[1]) * cell_km

    def offset(area: np.ndarray) -> dict[str, float]:
        return {"km_east": round(float(cols[area].mean() - IGNITION[1]) * cell_km, 2),
                "km_north": round(float(IGNITION[0] - rows[area].mean()) * cell_km, 2),
                "farthest_km": round(float(km[area].max()), 2)}

    changed = fuels["2016"] != fuels["2019"]
    lost_forest = (fuels["2016"] == FOREST) & (fuels["2019"] != FOREST)
    out = {
        "detections": sum(map(len, seen.values())),
        "hits": {"model": sum(bool(primary[m][c].any()) for m, cells in seen.items() for c in cells),
                 "no_spread": sum(bool(first[c].any()) for cells in seen.values() for c in cells)},
        "jaccard": {name: round(jaccard(area, scar), 4) for name, area in {**final, "no_spread": first}.items()},
        "area_from_ignition": {name: offset(area) for name, area in {**final, "scar": scar}.items()},
        "passes": {m: {"detections": len(cells),
                       "nearest_cell_km_median": round(float(np.median([km[c].min() for c in cells])), 2),
                       "nearest_cell_km_max": round(float(max(km[c].min() for c in cells)), 2),
                       "model_reach_km": round(float(km[primary[m]].max()), 2) if primary[m].any() else None}
                   for m, cells in sorted(seen.items())},
        "fuel_percent": {year: {"inside_scar": shares(fuel, scar), "outside": shares(fuel, ~scar)} for year, fuel in fuels.items()},
        "fuel_class_changed_percent": {"inside_scar": round(100 * float(changed[scar].mean()), 2),
                                       "outside": round(100 * float(changed[~scar].mean()), 2)},
        "cells_that_differ_between_primary_and_calm": int((final["primary"] != final["calm"]).sum()),
        "fuels_2019_run_percent": {
            "inside_scar": round(100 * float(scar[final["fuels-2019"]].mean()), 1),
            "forest_in_2016_but_not_in_2019": round(100 * float(lost_forest[final["fuels-2019"]].mean()), 1)},
    }
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
