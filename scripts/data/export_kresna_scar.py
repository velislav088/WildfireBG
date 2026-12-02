# SPDX-License-Identifier: GPL-3.0-or-later
"""Export the observed Kresna 2017 burned area as a small, simplified GeoJSON (T-072).

Reads the perimeter built by make_kresna_perimeter.py (WGS84) and writes one FeatureCollection
whose rings are simplified with the Douglas-Peucker rule to a tolerance in metres. The result is
meant for the web app (T-073) and carries its attribution. No dependency beyond the standard library.

    python scripts/data/export_kresna_scar.py --perimeter data/raw/kresna_2017_dnbr.geojson \
        --out docs/data/kresna-2017-observed-scar.geojson [--tolerance-m 30]
"""

import argparse
import json
import math
import sys

ATTRIBUTION = (
    "Contains modified Copernicus Sentinel data 2017. Burned area reconstructed by the "
    "WildfireBG project from Sentinel-2 L2A scenes of 22 August and 1 September 2017 "
    "(dNBR >= 0.1); it is an estimate, not a surveyed perimeter."
)
M_PER_DEG_LAT = 111_320.0


def _project(point, lat0):
    return (point[0] * M_PER_DEG_LAT * math.cos(math.radians(lat0)), point[1] * M_PER_DEG_LAT)


def _distance(p, a, b):
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def simplify(points: list, tolerance_m: float) -> list:
    """Douglas-Peucker on a list of [lon, lat]; keeps the first and last point."""
    if len(points) < 3:
        return points
    lat0 = points[0][1]
    flat = [_project(p, lat0) for p in points]
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        first, last = stack.pop()
        worst, index = 0.0, None
        for i in range(first + 1, last):
            d = _distance(flat[i], flat[first], flat[last])
            if d > worst:
                worst, index = d, i
        if index is not None and worst > tolerance_m:
            keep[index] = True
            stack += [(first, index), (index, last)]
    return [p for p, k in zip(points, keep) if k]


def simplify_ring(ring: list, tolerance_m: float) -> list | None:
    """A closed ring simplified, or None if fewer than four points (a triangle) are left."""
    body = simplify(ring[:-1], tolerance_m)
    if len(body) < 3:
        return None
    rounded = [[round(x, 5), round(y, 5)] for x, y in body]
    return rounded + [rounded[0]]


def export(perimeter: dict, tolerance_m: float) -> dict:
    features = []
    for feature in perimeter["features"]:
        geometry = feature["geometry"]
        polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
        kept = []
        for polygon in polygons:
            rings = [simplify_ring(r, tolerance_m) for r in polygon]
            if rings[0] is None:
                continue
            kept.append([rings[0]] + [r for r in rings[1:] if r is not None])
        if kept:
            features.append({"type": "Feature", "properties": {"name": "Kresna 2017 burned area (observed, estimated)"},
                             "geometry": {"type": "MultiPolygon", "coordinates": kept}})
    return {"type": "FeatureCollection", "attribution": ATTRIBUTION,
            "simplification_tolerance_m": tolerance_m, "features": features}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--perimeter", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--tolerance-m", type=float, default=30.0)
    args = parser.parse_args()
    with open(args.perimeter) as handle:
        result = export(json.load(handle), args.tolerance_m)
    with open(args.out, "w") as handle:
        json.dump(result, handle, separators=(",", ":"))
        handle.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
