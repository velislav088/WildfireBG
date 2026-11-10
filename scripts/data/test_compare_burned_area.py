# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for compare_burned_area.py (no network, no engine). Skipped (exit 77) without numpy/rasterio."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import numpy as np
    import rasterio
    from rasterio.crs import CRS
    from rasterio.transform import from_origin
except ImportError:
    sys.exit(77)  # numpy or rasterio missing: skip, like the other data tests

import compare_burned_area as cmp

UTM = "EPSG:32634"


def grid(values, x0=670920.0, crs=UTM, size=30):
    return cmp.Grid(np.asarray(values), CRS.from_user_input(crs), from_origin(x0, 4637490.0, size, size))


class CompareTests(unittest.TestCase):
    def test_jaccard_known_values(self):
        a = np.array([[1, 1, 0, 0]], dtype=bool)
        b = np.array([[0, 1, 1, 0]], dtype=bool)
        self.assertAlmostEqual(cmp.jaccard(a, b), 1 / 3)
        self.assertEqual(cmp.jaccard(a, a), 1.0)
        self.assertEqual(cmp.jaccard(np.zeros((1, 2), bool), np.zeros((1, 2), bool)), 0.0)

    def test_compare_thresholds_and_areas(self):
        out = cmp.compare(grid([[1.0, 0.6, 0.4, 0.0]]), grid([[1, 1, 0, 0]]), [0.3, 0.5, 0.7])
        self.assertEqual(out["observed_ha"], round(2 * 0.09, 1))
        self.assertEqual(out["expected_burned_ha"], round(2.0 * 0.09, 1))
        self.assertEqual([t["jaccard"] for t in out["thresholds"]], [round(2 / 3, 4), 1.0, 0.5])
        self.assertEqual([t["predicted_ha"] for t in out["thresholds"]], [0.3, 0.2, 0.1])

    def test_cell_area_comes_from_the_transform(self):
        self.assertAlmostEqual(grid(np.ones((1, 1)), size=100).cell_ha, 1.0)

    def test_shape_mismatch_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "shape"):
            cmp.compare(grid(np.zeros((2, 2))), grid(np.zeros((1, 2))), [0.5])

    def test_shifted_grid_of_the_same_shape_is_an_error(self):
        # Two 2x2 rasters 100 km apart used to score 1.0: same shape, different place.
        with self.assertRaisesRegex(ValueError, "transform"):
            cmp.compare(grid(np.ones((2, 2))), grid(np.ones((2, 2)), x0=770920.0), [0.5])

    def test_different_cell_size_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "transform"):
            cmp.compare(grid(np.ones((2, 2))), grid(np.ones((2, 2)), size=60), [0.5])

    def test_different_crs_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "CRS"):
            cmp.compare(grid(np.ones((2, 2))), grid(np.ones((2, 2)), crs="EPSG:32635"), [0.5])

    def test_geographic_crs_has_no_area(self):
        geographic = cmp.Grid(np.ones((1, 1)), CRS.from_epsg(4326), from_origin(0, 0, 0.1, 0.1))
        with self.assertRaises(ValueError):
            geographic.cell_ha

    def test_command_line_rejects_shifted_rasters(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp, "run")
            run.mkdir()
            for path, x0 in ((run / "burn_probability.tif", 670920.0), (Path(tmp, "observed.tif"), 770920.0)):
                with rasterio.open(
                    path, "w", driver="GTiff", height=2, width=2, count=1, dtype="float32",
                    crs=UTM, transform=from_origin(x0, 4637490.0, 30, 30),
                ) as out:
                    out.write(np.ones((2, 2), dtype="float32"), 1)
            sys.argv = ["x", "--observed", str(Path(tmp, "observed.tif")), "--run", f"r={run}"]
            self.assertEqual(cmp.main(), 2)


if __name__ == "__main__":
    unittest.main()
