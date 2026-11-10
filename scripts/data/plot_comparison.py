# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw the Kresna 2017 comparison figure (T-011b): observed scar, predicted area and ignition.

Two panels on a hillshade of the tile: the primary run and the best-scoring run of the plan. Each
shows the observed burned area (red outline and light fill), the cells with burn probability at or
above the threshold (blue) and the assumed ignition cell (star). Needs matplotlib in addition to the
packages of requirements.txt.

    python scripts/data/plot_comparison.py --landscape data/landscapes/kresna \
        --observed data/landscapes/kresna/observed_burned_2017.tif \
        --panel "Primary: 6 m/s toward 225°, 400 steps=data/runs/primary/out" \
        --panel "Best of eleven: 6 m/s toward 90°, 400 steps=data/runs/dir90/out" \
        --ignition-row 247 --ignition-col 262 --threshold 0.5 --out docs/model/figures/kresna-comparison.png
"""

import argparse
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from compare_burned_area import compare, read  # noqa: E402


def hillshade(elevation: np.ndarray, cell_m: float, azimuth: float = 315.0, altitude: float = 45.0) -> np.ndarray:
    gy, gx = np.gradient(elevation.astype(float), cell_m)
    slope = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    az, alt = np.radians(360 - azimuth + 90), np.radians(altitude)
    shaded = np.sin(alt) * np.sin(slope) + np.cos(alt) * np.cos(slope) * np.cos(az - aspect)
    return np.clip(shaded, 0, 1)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--landscape", required=True)
    parser.add_argument("--observed", required=True)
    parser.add_argument("--panel", action="append", required=True, help="title=run output directory")
    parser.add_argument("--ignition-row", type=int, required=True)
    parser.add_argument("--ignition-col", type=int, required=True)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    elevation = read(f"{args.landscape}/elevation.tif")
    observed = read(args.observed)
    cell_m = abs(observed.transform.a)
    shade = hillshade(elevation.values, cell_m)
    obs = observed.values > 0
    rows, cols = obs.shape
    extent_km = (0, cols * cell_m / 1000, 0, rows * cell_m / 1000)

    fig, axes = plt.subplots(1, len(args.panel), figsize=(6.2 * len(args.panel), 6.4), squeeze=False)
    for ax, item in zip(axes[0], args.panel):
        title, _, directory = item.rpartition("=")
        probability = read(f"{directory}/burn_probability.tif")
        score = compare(probability, observed, [args.threshold])["thresholds"][0]
        pred = probability.values >= args.threshold
        ax.imshow(shade, cmap="gray", vmin=0, vmax=1, extent=extent_km, alpha=0.9)
        ax.imshow(np.ma.masked_where(~pred, pred), cmap=ListedColormap(["#1f5fad"]), alpha=0.55, extent=extent_km)
        ax.imshow(np.ma.masked_where(~obs, obs), cmap=ListedColormap(["#c53a12"]), alpha=0.25, extent=extent_km)
        ax.contour(np.flipud(obs.astype(float)), levels=[0.5], colors="#c53a12", linewidths=1.2, extent=extent_km)
        ax.plot((args.ignition_col + 0.5) * cell_m / 1000, (rows - args.ignition_row - 0.5) * cell_m / 1000,
                marker="*", markersize=15, color="white", markeredgecolor="black", linestyle="none")
        ax.set_title(f"{title}\nJaccard {score['jaccard']:.2f} at p ≥ {args.threshold:g}", fontsize=10)
        ax.set_xlabel("east, km from the west edge of the tile")
        ax.set_ylabel("north, km from the south edge")
        ax.set_aspect("equal")
    handles = [
        Patch(facecolor="#1f5fad", alpha=0.55, label=f"model: burn probability ≥ {args.threshold:g}"),
        Patch(facecolor="#c53a12", alpha=0.25, edgecolor="#c53a12", label="observed burned area, 2017 (Sentinel-2 dNBR)"),
        plt.Line2D([], [], marker="*", color="white", markeredgecolor="black", markersize=12, linestyle="none",
                   label="assumed ignition cell"),
    ]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.03), ncol=3, frameon=False, fontsize=9)
    fig.suptitle("Kresna Gorge 2017: model versus observed burned area (500 members, seed 42)", fontsize=11)
    fig.text(0.5, 0.005, "Hillshade of the Copernicus DEM GLO-30. Contains modified Copernicus Sentinel data 2017.",
             ha="center", fontsize=7)
    # Reserve a separate footer band for the legend and attribution below the axis titles.
    fig.tight_layout(rect=(0, 0.14, 1, 0.95))
    fig.savefig(args.out, dpi=90)
    return 0


if __name__ == "__main__":
    sys.exit(main())
