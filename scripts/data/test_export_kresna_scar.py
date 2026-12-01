# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for export_kresna_scar.py (standard library only)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_kresna_scar as ex


class ExportTests(unittest.TestCase):
    def test_collinear_points_are_dropped_and_corners_kept(self):
        line = [[23.0, 41.0], [23.001, 41.0], [23.002, 41.0], [23.002, 41.001]]
        self.assertEqual(ex.simplify(line, 5.0), [[23.0, 41.0], [23.002, 41.0], [23.002, 41.001]])

    def test_ring_stays_closed_and_tiny_ring_is_dropped(self):
        ring = [[23.0, 41.0], [23.01, 41.0], [23.01, 41.01], [23.0, 41.01], [23.0, 41.0]]
        out = ex.simplify_ring(ring, 30.0)
        self.assertEqual(out[0], out[-1])
        self.assertEqual(len(out), 5)
        self.assertIsNone(ex.simplify_ring([[23.0, 41.0], [23.00001, 41.0], [23.0, 41.0]], 30.0))

    def test_export_carries_the_attribution_and_a_multipolygon(self):
        ring = [[23.0, 41.0], [23.01, 41.0], [23.01, 41.01], [23.0, 41.01], [23.0, 41.0]]
        perimeter = {"features": [{"geometry": {"type": "Polygon", "coordinates": [ring]}}]}
        out = ex.export(perimeter, 30.0)
        self.assertIn("Copernicus Sentinel", out["attribution"])
        self.assertEqual(out["features"][0]["geometry"]["type"], "MultiPolygon")


if __name__ == "__main__":
    unittest.main()
