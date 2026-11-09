#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for rasterize_perimeter.py (T-011a). Standard library unittest plus numpy and rasterio.

Run: python scripts/data/test_rasterize_perimeter.py
Exit code 77 means numpy or rasterio is missing and the test is skipped (CTest SKIP_RETURN_CODE).
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import numpy as np
    import rasterio
    from rasterio.transform import from_origin
    from rasterio.warp import transform as warp_points
except ImportError:
    print("numpy or rasterio not installed; skipping")
    sys.exit(77)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rasterize_perimeter as rp  # noqa: E402

CRS = "EPSG:32634"  # the Kresna tile's CRS
X0, Y0, CELL, SIZE = 670_000.0, 4_630_000.0, 30.0, 10


def cell_ring(row0: int, col0: int, rows: int, cols: int) -> list[list[float]]:
    """A ring on cell edges in lon/lat, covering rows x cols cells from (row0, col0)."""
    xs = [X0 + col0 * CELL, X0 + (col0 + cols) * CELL]
    ys = [Y0 - row0 * CELL, Y0 - (row0 + rows) * CELL]
    corners = [(xs[0], ys[0]), (xs[1], ys[0]), (xs[1], ys[1]), (xs[0], ys[1]), (xs[0], ys[0])]
    lons, lats = warp_points(CRS, "EPSG:4326", [c[0] for c in corners], [c[1] for c in corners])
    return [[lon, lat] for lon, lat in zip(lons, lats)]


class RasterizePerimeterTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.landscape = self.dir / "tile"
        self.landscape.mkdir()
        with rasterio.open(
            self.landscape / "fuel.tif", "w", driver="GTiff", dtype="uint8", count=1,
            height=SIZE, width=SIZE, crs=CRS, transform=from_origin(X0, Y0, CELL, CELL),
        ) as dst:
            dst.write(np.full((SIZE, SIZE), 3, dtype="uint8"), 1)
        self.out = self.dir / "out" / "observed.tif"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write(self, doc: dict) -> Path:
        path = self.dir / "perimeter.geojson"
        path.write_text(json.dumps(doc), encoding="utf-8")
        return path

    def run_rp(self, doc: dict) -> tuple[dict, np.ndarray]:
        summary = rp.rasterize_perimeter(self.write(doc), self.landscape, self.out)
        with rasterio.open(self.out) as src:
            self.assertEqual(src.crs.to_string(), CRS)
            self.assertEqual((src.height, src.width), (SIZE, SIZE))
            self.assertEqual(src.transform, from_origin(X0, Y0, CELL, CELL))
            return summary, src.read(1)

    def test_square_burns_exactly_the_covered_cells(self) -> None:
        geom = {"type": "Polygon", "coordinates": [cell_ring(2, 3, 3, 4)]}
        summary, burned = self.run_rp({"type": "Feature", "geometry": geom, "properties": {}})
        expected = np.zeros((SIZE, SIZE), dtype="uint8")
        expected[2:5, 3:7] = 1
        np.testing.assert_array_equal(burned, expected)
        self.assertEqual(summary["burned_cells"], 12)
        self.assertAlmostEqual(summary["burned_area_ha"], 12 * 0.09)
        self.assertFalse(summary["perimeter_extends_beyond_tile"])

    def test_hole_is_not_burned(self) -> None:
        geom = {"type": "Polygon", "coordinates": [cell_ring(2, 3, 3, 4), cell_ring(3, 4, 1, 1)]}
        _, burned = self.run_rp({"type": "FeatureCollection", "features": [
            {"type": "Feature", "geometry": geom, "properties": {}}]})
        self.assertEqual(int(burned.sum()), 11)
        self.assertEqual(burned[3, 4], 0)

    def test_multipolygon_and_clipping_are_reported(self) -> None:
        geom = {"type": "MultiPolygon", "coordinates": [
            [cell_ring(0, 0, 1, 1)], [cell_ring(8, 8, 4, 4)]]}  # second part leaves the tile
        summary, burned = self.run_rp(geom)
        self.assertEqual(int(burned.sum()), 1 + 4)  # 1 cell + the 2 x 2 inside the tile
        self.assertTrue(summary["perimeter_extends_beyond_tile"])

    def test_non_wgs84_crs_is_rejected(self) -> None:
        doc = {"type": "FeatureCollection", "crs": {"type": "name", "properties": {
            "name": "urn:ogc:def:crs:EPSG::32634"}}, "features": []}
        with self.assertRaises(rp.PerimeterError):
            rp.load_geometries(self.write(doc))

    def test_no_polygon_is_rejected(self) -> None:
        doc = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [23.1, 41.8]}}
        with self.assertRaises(rp.PerimeterError):
            rp.load_geometries(self.write(doc))
        self.assertEqual(rp.main(["--perimeter", str(self.dir / "perimeter.geojson"),
                                  "--landscape", str(self.landscape), "--out", str(self.out)]), 2)


if __name__ == "__main__":
    unittest.main()
