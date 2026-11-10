# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for compare_burned_area.py (no network, no engine). Skipped (exit 77) without numpy/rasterio."""

import sys
import unittest

try:
    import numpy as np

    import compare_burned_area as cmp
except ImportError:
    sys.exit(77)


class CompareTests(unittest.TestCase):
    def test_jaccard_known_values(self):
        a = np.array([[1, 1, 0, 0]], dtype=bool)
        b = np.array([[0, 1, 1, 0]], dtype=bool)
        self.assertAlmostEqual(cmp.jaccard(a, b), 1 / 3)
        self.assertEqual(cmp.jaccard(a, a), 1.0)
        self.assertEqual(cmp.jaccard(np.zeros((1, 2), bool), np.zeros((1, 2), bool)), 0.0)

    def test_compare_thresholds_and_areas(self):
        p = np.array([[1.0, 0.6, 0.4, 0.0]], dtype=np.float32)
        o = np.array([[1, 1, 0, 0]], dtype=np.uint8)
        out = cmp.compare(p, o, [0.3, 0.5, 0.7])
        self.assertEqual(out["observed_ha"], round(2 * 0.09, 1))
        self.assertEqual(out["expected_burned_ha"], round(2.0 * 0.09, 1))
        self.assertEqual([t["jaccard"] for t in out["thresholds"]], [round(2 / 3, 4), 1.0, 0.5])
        self.assertEqual([t["predicted_ha"] for t in out["thresholds"]], [0.3, 0.2, 0.1])

    def test_grid_mismatch_is_an_error(self):
        with self.assertRaises(ValueError):
            cmp.compare(np.zeros((2, 2)), np.zeros((1, 2)), [0.5])


if __name__ == "__main__":
    unittest.main()
