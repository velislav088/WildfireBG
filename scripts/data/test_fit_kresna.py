# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the pure parts of fit_kresna.py (no engine). Skipped (exit 77) without numpy/rasterio."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import numpy as np
    import fit_kresna as fit
except ImportError:
    sys.exit(77)


class FitTests(unittest.TestCase):
    def test_dilation_is_square_and_does_not_wrap(self):
        mask = np.zeros((7, 7), bool)
        mask[0, 0] = True
        out = fit.dilate_square(mask, 2)
        self.assertEqual(int(out.sum()), 9)
        self.assertFalse(out[6, 6] or out[0, 6] or out[6, 0])

    def test_candidates_are_burnable_and_near_the_scar(self):
        fuel = np.ones((9, 9), np.uint8)
        fuel[4, 5] = 0
        observed = np.zeros((9, 9), np.uint8)
        observed[4, 4] = 1
        cells = {tuple(c) for c in fit.candidate_cells(fuel, observed, 1)}
        self.assertEqual(len(cells), 8)  # 3x3 minus the unburnable cell
        self.assertNotIn((4, 5), cells)

    def test_same_seed_same_settings_and_limits_hold(self):
        cells = np.array([[1, 2], [3, 4], [5, 6]])
        a = fit.sample_settings(np.random.default_rng(7), cells, 50)
        b = fit.sample_settings(np.random.default_rng(7), cells, 50)
        self.assertEqual(a, b)
        for s in a:
            self.assertTrue(0 <= s["wind"]["speed_ms"] <= fit.WIND_SPEED_MAX)
            self.assertTrue(0 <= s["wind"]["toward_deg"] < 360.01)
            self.assertTrue(fit.STEPS_MIN <= s["max_steps"] <= fit.STEPS_MAX)

    def test_ranking_prefers_the_headline_then_the_lower_run(self):
        def r(run, j05, j03):
            return {"run": run, "thresholds": [{"threshold": 0.3, "jaccard": j03},
                                                {"threshold": 0.5, "jaccard": j05},
                                                {"threshold": 0.7, "jaccard": 0.0}]}
        ordered = sorted([r(2, 0.1, 0.2), r(1, 0.1, 0.2), r(3, 0.3, 0.0)], key=fit.rank_key)
        self.assertEqual([x["run"] for x in ordered], [3, 1, 2])


if __name__ == "__main__":
    unittest.main()
