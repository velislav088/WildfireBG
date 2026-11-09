#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Rasterise an observed burned-area perimeter onto a landscape grid (T-011a).

The perimeter is a GeoJSON file (RFC 7946: longitude and latitude, WGS 84) kept outside git.
The output is a single-band uint8 GeoTIFF on exactly the grid of the landscape's `fuel.tif`
(same CRS, transform and size): 1 = observed burned, 0 = not burned.

Rule: a cell is burned when its centre lies inside the perimeter (rasterio `all_touched=False`).
Holes in polygons are respected. Cells outside the tile are not represented; the summary
reports whether the perimeter extends beyond the tile, so a clipped comparison is not silent.

Usage:
    python scripts/data/rasterize_perimeter.py --perimeter <outside-git>/kresna_2017.geojson \
        --landscape data/landscapes/kresna --out data/landscapes/kresna/observed_burned_2017.tif

Prints one JSON summary line on stdout. Needs numpy and rasterio (scripts/data/requirements.txt).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.warp import transform_geom

WGS84_NAMES = {
    "urn:ogc:def:crs:OGC:1.3:CRS84",
    "urn:ogc:def:crs:OGC::CRS84",
    "urn:ogc:def:crs:EPSG::4326",
    "EPSG:4326",
}


class PerimeterError(ValueError):
    """The perimeter file is not usable."""


def load_geometries(path: Path) -> list[dict]:
    """Return the Polygon and MultiPolygon geometries of a GeoJSON file, in WGS 84."""
    doc = json.loads(path.read_text(encoding="utf-8"))
    crs = doc.get("crs", {}).get("properties", {}).get("name") if isinstance(doc, dict) else None
    if crs is not None and crs not in WGS84_NAMES:
        raise PerimeterError(f"perimeter CRS {crs!r} is not WGS 84; reproject it first")
    if doc.get("type") == "FeatureCollection":
        geoms = [f.get("geometry") for f in doc.get("features", [])]
    elif doc.get("type") == "Feature":
        geoms = [doc.get("geometry")]
    else:
        geoms = [doc]
    polys = [g for g in geoms if g and g.get("type") in ("Polygon", "MultiPolygon")]
    if not polys:
        raise PerimeterError("no Polygon or MultiPolygon geometry in the perimeter file")
    return polys


def _outer_points(geom: dict):
    rings = [geom["coordinates"][0]] if geom["type"] == "Polygon" else [
        p[0] for p in geom["coordinates"]
    ]
    for ring in rings:
        yield from ring


def rasterize_perimeter(perimeter: Path, landscape: Path, out: Path) -> dict:
    fuel_path = landscape / "fuel.tif"
    with rasterio.open(fuel_path) as ref:
        crs, transform, shape = ref.crs, ref.transform, (ref.height, ref.width)
        bounds = ref.bounds

    geoms = [transform_geom("EPSG:4326", crs, g) for g in load_geometries(perimeter)]
    burned = rasterize(
        [(g, 1) for g in geoms],
        out_shape=shape,
        transform=transform,
        fill=0,
        all_touched=False,
        dtype="uint8",
    )

    extends_beyond = any(
        not (bounds.left <= x <= bounds.right and bounds.bottom <= y <= bounds.top)
        for g in geoms
        for x, y, *_ in _outer_points(g)
    )

    out.parent.mkdir(parents=True, exist_ok=True)
    profile = {
        "driver": "GTiff",
        "dtype": "uint8",
        "count": 1,
        "height": shape[0],
        "width": shape[1],
        "crs": crs,
        "transform": transform,
    }
    with rasterio.open(out, "w", **profile) as dst:
        dst.write(burned, 1)

    cell_ha = abs(transform.a * transform.e) / 10_000
    count = int(np.count_nonzero(burned))
    return {
        "perimeter_sha256": hashlib.sha256(perimeter.read_bytes()).hexdigest(),
        "landscape": str(landscape),
        "out": str(out),
        "burned_cells": count,
        "burned_area_ha": round(count * cell_ha, 2),
        "perimeter_extends_beyond_tile": extends_beyond,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--perimeter", type=Path, required=True, help="GeoJSON, outside git")
    parser.add_argument("--landscape", type=Path, required=True, help="directory with fuel.tif")
    parser.add_argument("--out", type=Path, required=True, help="output GeoTIFF path")
    args = parser.parse_args(argv)
    try:
        summary = rasterize_perimeter(args.perimeter, args.landscape, args.out)
    except (OSError, PerimeterError, json.JSONDecodeError, rasterio.errors.RasterioError) as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}))
        return 2
    print(json.dumps({"status": "succeeded", **summary}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
