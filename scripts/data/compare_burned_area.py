# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare burn-probability rasters with the observed burned area (T-011b).

For each run directory (holding burn_probability.tif) prints, per threshold, the Jaccard index
J = |P and O| / |P or O|, where O is the observed burned-area raster and P the cells with burn
probability >= threshold, plus the predicted area and the expected burned area in hectares.

The rasters must be on the same grid: same shape, same CRS and the same affine transform. A
different grid is an error, not a score. Areas come from the pixel size of the (projected) grid.
Output is one JSON object per run on stdout.

    python scripts/data/compare_burned_area.py --observed observed_burned_2017.tif \
        --run primary=runs/primary --run steps100=runs/steps100 [--thresholds 0.3 0.5 0.7]
"""

import argparse
import json
import sys
from dataclasses import dataclass

import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.transform import Affine


@dataclass
class Grid:
    """A raster with the metadata that decides whether two rasters can be compared."""

    values: np.ndarray
    crs: CRS | None
    transform: Affine

    @property
    def cell_ha(self) -> float:
        if self.crs is None or not self.crs.is_projected:
            raise ValueError("areas need a projected CRS (metres)")
        a, b, _, d, e, f = self.transform[:6]
        return abs(a * e - b * d) / 10_000.0


def check_same_grid(left: Grid, right: Grid) -> None:
    if left.values.shape != right.values.shape:
        raise ValueError(f"grid mismatch: shape {left.values.shape} vs {right.values.shape}")
    if left.crs != right.crs:
        raise ValueError(f"grid mismatch: CRS {left.crs} vs {right.crs}")
    if not all(abs(x - y) < 1e-6 for x, y in zip(left.transform[:6], right.transform[:6])):
        raise ValueError(f"grid mismatch: transform {left.transform} vs {right.transform}")


def jaccard(predicted: np.ndarray, observed: np.ndarray) -> float:
    union = np.logical_or(predicted, observed).sum()
    return float(np.logical_and(predicted, observed).sum() / union) if union else 0.0


def compare(probability: Grid, observed: Grid, thresholds: list[float]) -> dict:
    check_same_grid(probability, observed)
    cell_ha = observed.cell_ha
    obs = observed.values > 0
    result = {
        "observed_ha": round(float(obs.sum() * cell_ha), 1),
        "expected_burned_ha": round(float(probability.values.sum() * cell_ha), 1),
        "thresholds": [],
    }
    for threshold in thresholds:
        pred = probability.values >= threshold
        result["thresholds"].append(
            {
                "threshold": threshold,
                "predicted_ha": round(float(pred.sum() * cell_ha), 1),
                "jaccard": round(jaccard(pred, obs), 4),
            }
        )
    return result


def read(path: str) -> Grid:
    with rasterio.open(path) as raster:
        return Grid(raster.read(1), raster.crs, raster.transform)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--observed", required=True)
    parser.add_argument("--run", action="append", required=True, help="name=directory")
    parser.add_argument("--thresholds", nargs="+", type=float, default=[0.3, 0.5, 0.7])
    args = parser.parse_args()
    observed = read(args.observed)
    try:
        for item in args.run:
            name, _, directory = item.partition("=")
            probability = read(f"{directory}/burn_probability.tif")
            print(json.dumps({"run": name, **compare(probability, observed, args.thresholds)}))
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
