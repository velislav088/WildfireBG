#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare two fuel layers of one landscape grid, overall and inside the observed scar (A2).

  python scripts/data/compare_fuel_epochs.py --before data/cache/backtest-v2/kresna-prefire-2016 \
      --after data/landscapes/kresna --scar docs/data/kresna-2017-observed-scar.geojson \
      --out data/cache/backtest-v2/fuel-epochs.json

The Kresna fuel layer comes from the 2019 epoch of the Copernicus land cover, after the fire of
August 2017. The back-test v2 rebuilds it from the 2016 epoch (ADR-0029, item 19). This script says
how much the two differ: the cells of each fuel class, the difference, and every change of class
("forest -> shrub"), for the whole tile, inside the scar and outside it.

The scar mask uses the rule of rasterize_perimeter.py: a cell is inside when its centre is inside
the polygon. The scar is the simplified GeoJSON committed in docs/data/ (30 m tolerance), so its
cell count differs slightly from observed_burned_2017.tif.

Needs numpy, and rasterio for the scar mask and for reading the rasters.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

FUEL_NAMES = {0: "non_burnable", 1: "grass", 2: "shrub", 3: "forest", 4: "cropland_low"}


class CompareError(Exception):
    pass


def class_counts(fuel: np.ndarray, mask: np.ndarray | None = None) -> dict[str, int]:
    values = fuel if mask is None else fuel[mask]
    return {name: int((values == code).sum()) for code, name in FUEL_NAMES.items()}


def changes(before: np.ndarray, after: np.ndarray, mask: np.ndarray | None = None) -> dict[str, int]:
    """Cells that changed class, as {"before -> after": cells}, largest first."""
    if mask is None:
        mask = np.ones(before.shape, dtype=bool)
    changed = mask & (before != after)
    pairs: dict[str, int] = {}
    for b, a in zip(before[changed].tolist(), after[changed].tolist(), strict=True):
        key = f"{FUEL_NAMES[b]} -> {FUEL_NAMES[a]}"
        pairs[key] = pairs.get(key, 0) + 1
    return dict(sorted(pairs.items(), key=lambda kv: (-kv[1], kv[0])))


def _part(before: np.ndarray, after: np.ndarray, mask: np.ndarray, cell_area_ha: float) -> dict:
    b, a = class_counts(before, mask), class_counts(after, mask)
    changed = int((mask & (before != after)).sum())
    return {
        "cells": int(mask.sum()),
        "before": b,
        "after": a,
        "difference": {k: a[k] - b[k] for k in b},
        "changed_cells": changed,
        "changed_ha": round(changed * cell_area_ha, 2),
        "changed_fraction": round(changed / max(int(mask.sum()), 1), 4),
        "changes": changes(before, after, mask),
    }


def compare(before: np.ndarray, after: np.ndarray, scar: np.ndarray, cell_area_ha: float) -> dict:
    if before.shape != after.shape or before.shape != scar.shape:
        raise CompareError(f"grids differ: {before.shape}, {after.shape}, scar {scar.shape}")
    everywhere = np.ones(before.shape, dtype=bool)
    return {
        "all": _part(before, after, everywhere, cell_area_ha),
        "scar": _part(before, after, scar, cell_area_ha),
        "outside_scar": _part(before, after, ~scar, cell_area_ha),
    }


def read_fuel(landscape: Path):
    import rasterio

    with rasterio.open(landscape / "fuel.tif") as src:
        return src.read(1), src.crs, src.transform


def scar_mask(geojson: Path, fuel_tif: Path) -> np.ndarray:
    import rasterio
    from rasterio.features import rasterize
    from rasterio.warp import transform_geom
    from rasterize_perimeter import load_geometries

    with rasterio.open(fuel_tif) as ref:
        crs, transform, shape = ref.crs, ref.transform, (ref.height, ref.width)
    geoms = [transform_geom("EPSG:4326", crs, g) for g in load_geometries(geojson)]
    burned = rasterize([(g, 1) for g in geoms], out_shape=shape, transform=transform, fill=0, all_touched=False,
                       dtype="uint8")
    return burned.astype(bool)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--before", type=Path, required=True, help="landscape directory of the earlier epoch")
    parser.add_argument("--after", type=Path, required=True, help="landscape directory of the later epoch")
    parser.add_argument("--scar", type=Path, required=True, help="observed scar GeoJSON (WGS 84)")
    parser.add_argument("--out", type=Path, required=True, help="summary JSON, under data/cache/")
    args = parser.parse_args()
    before, crs_b, tr_b = read_fuel(args.before)
    after, crs_a, tr_a = read_fuel(args.after)
    if crs_b != crs_a or tr_b != tr_a:
        print("error: the two landscapes are not on the same grid", file=sys.stderr)
        return 1
    try:
        result = compare(before, after, scar_mask(args.scar, args.before / "fuel.tif"),
                         cell_area_ha=abs(tr_b.a * tr_b.e) / 10_000)
    except CompareError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    result["inputs"] = {
        "before_fuel_sha256": sha256_file(args.before / "fuel.tif"),
        "after_fuel_sha256": sha256_file(args.after / "fuel.tif"),
        "scar_sha256": sha256_file(args.scar),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
