#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for compare_fuel_epochs.py (A2): class counts and changes of two fuel layers.

No network. Run: python scripts/data/test_compare_fuel_epochs.py
Exit code 77 means numpy is missing (CTest SKIP_RETURN_CODE). The scar-mask test needs rasterio
and skips itself without it.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import numpy as np
except ImportError:
    print("numpy not installed; skipping")
    sys.exit(77)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_fuel_epochs as cf
import geotiff_subset

try:
    import rasterio  # noqa: F401

    HAVE_RASTERIO = True
except ImportError:
    HAVE_RASTERIO = False

BEFORE = np.array([[3, 3, 3], [2, 1, 0], [4, 3, 3]], dtype=np.uint8)
AFTER = np.array([[3, 2, 3], [2, 1, 0], [4, 1, 1]], dtype=np.uint8)
SCAR = np.array([[False, True, False], [False, False, False], [False, True, True]])


class CountTest(unittest.TestCase):
    def test_counts_every_class(self) -> None:
        self.assertEqual(cf.class_counts(BEFORE), {"non_burnable": 1, "grass": 1, "shrub": 1, "forest": 5,
                                                   "cropland_low": 1})

    def test_counts_inside_a_mask(self) -> None:
        self.assertEqual(cf.class_counts(AFTER, SCAR), {"non_burnable": 0, "grass": 2, "shrub": 1, "forest": 0,
                                                        "cropland_low": 0})

    def test_changes(self) -> None:
        self.assertEqual(cf.changes(BEFORE, AFTER), {"forest -> shrub": 1, "forest -> grass": 2})
        self.assertEqual(cf.changes(BEFORE, AFTER, ~SCAR), {})

    def test_comparison(self) -> None:
        out = cf.compare(BEFORE, AFTER, SCAR, cell_area_ha=0.09)
        self.assertEqual(out["all"]["cells"], 9)
        self.assertEqual(out["all"]["changed_cells"], 3)
        self.assertEqual(out["scar"]["cells"], 3)
        self.assertEqual(out["scar"]["changed_cells"], 3)
        self.assertEqual(out["scar"]["difference"]["forest"], -3)
        self.assertEqual(out["scar"]["difference"]["grass"], 2)
        self.assertAlmostEqual(out["scar"]["changed_ha"], 0.27)
        self.assertEqual(out["outside_scar"]["changed_cells"], 0)
        json.dumps(out)

    def test_grids_must_match(self) -> None:
        with self.assertRaises(cf.CompareError):
            cf.compare(BEFORE, AFTER[:2], SCAR, cell_area_ha=0.09)


@unittest.skipUnless(HAVE_RASTERIO, "rasterio not installed")
class ScarMaskTest(unittest.TestCase):
    def test_cell_centres_inside_the_polygon(self) -> None:
        # 4 x 4 cells of 30 m in UTM 34N; the polygon covers the two left columns' centres.
        fuel = np.ones((4, 4), dtype=np.uint8)
        x0, y0 = 670920.0, 4637490.0
        from rasterio.warp import transform

        xs = [x0 + 1, x0 + 59, x0 + 59, x0 + 1, x0 + 1]
        ys = [y0 - 1, y0 - 1, y0 - 119, y0 - 119, y0 - 1]
        lons, lats = transform("EPSG:32634", "EPSG:4326", xs, ys)
        geojson = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {}, "geometry": {
            "type": "Polygon", "coordinates": [[[lo, la] for lo, la in zip(lons, lats)]]}}]}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "fuel.tif").write_bytes(geotiff_subset.geotiff_bytes(fuel, 30.0, x0, y0, 32634))
            (Path(d) / "scar.geojson").write_text(json.dumps(geojson), encoding="utf-8")
            mask = cf.scar_mask(Path(d) / "scar.geojson", Path(d) / "fuel.tif")
        self.assertEqual(mask.sum(), 8)
        self.assertTrue(mask[:, :2].all())


if __name__ == "__main__":
    unittest.main()
