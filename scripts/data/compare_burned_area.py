# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare burn-probability rasters with the observed burned area (T-011b).

For each run directory (holding burn_probability.tif) prints, per threshold, the Jaccard index
J = |P and O| / |P or O|, where O is the observed burned-area raster and P the cells with burn
probability >= threshold, plus the predicted area and the expected burned area in hectares.
Rasters must be on the same grid. Output is one JSON object per run on stdout.

    python scripts/data/compare_burned_area.py --observed observed_burned_2017.tif \
        --run primary=runs/primary --run steps100=runs/steps100 [--thresholds 0.3 0.5 0.7]
"""

import argparse
import json
import sys

import numpy as np
import rasterio

CELL_HA = 0.09  # 30 m x 30 m


def jaccard(predicted: np.ndarray, observed: np.ndarray) -> float:
    union = np.logical_or(predicted, observed).sum()
    return float(np.logical_and(predicted, observed).sum() / union) if union else 0.0


def compare(probability: np.ndarray, observed: np.ndarray, thresholds: list[float]) -> dict:
    if probability.shape != observed.shape:
        raise ValueError(f"grid mismatch: {probability.shape} vs {observed.shape}")
    obs = observed > 0
    result = {
        "observed_ha": round(float(obs.sum() * CELL_HA), 1),
        "expected_burned_ha": round(float(probability.sum() * CELL_HA), 1),
        "thresholds": [],
    }
    for threshold in thresholds:
        pred = probability >= threshold
        result["thresholds"].append(
            {
                "threshold": threshold,
                "predicted_ha": round(float(pred.sum() * CELL_HA), 1),
                "jaccard": round(jaccard(pred, obs), 4),
            }
        )
    return result


def read(path: str) -> np.ndarray:
    with rasterio.open(path) as raster:
        return raster.read(1)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--observed", required=True)
    parser.add_argument("--run", action="append", required=True, help="name=directory")
    parser.add_argument("--thresholds", nargs="+", type=float, default=[0.3, 0.5, 0.7])
    args = parser.parse_args()
    observed = read(args.observed)
    for item in args.run:
        name, _, directory = item.partition("=")
        probability = read(f"{directory}/burn_probability.tif")
        print(json.dumps({"run": name, **compare(probability, observed, args.thresholds)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
