# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for fire_targets.py (ADR-0029, A1 calibration). Standard library only."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fire_targets as f

GRASS, SHRUB, FOREST, CROPLAND = 1, 2, 3, 4


class PublishedModelTests(unittest.TestCase):
    def test_cheney_at_the_dry_day(self):
        self.assertEqual(round(f.cheney_m_per_min(12.0), 1), 235.5)
        self.assertEqual(round(f.cheney_m_per_min(2.0), 1), 36.5)
        self.assertEqual(round(f.cheney_m_per_min(0.0), 1), 0.7)

    def test_wind_adjustment_factors(self):
        self.assertEqual(round(f.waf_sheltered(15.0, 0.5, 0.4), 3), 0.173)
        self.assertEqual(round(f.waf_unsheltered(1.0), 3), 0.362)

    def test_a_thin_canopy_is_not_sheltered(self):
        with self.assertRaises(ValueError):
            f.waf_sheltered(15.0, 0.1, 0.4)  # crown fill 0.013 < 0.05

    def test_the_dry_day_cures_all_herbaceous_load(self):
        # 1.333 - 1.11 * 0.30 = 1.0: everything moves to dead, also at exactly 30 %.
        dead, live = f.particles(f.FUEL_MODELS["TU1"], f.D1L1)
        self.assertEqual([p for p in live if p[1] == f.FUEL_MODELS["TU1"].savr_herb], [])
        self.assertEqual(len(dead), 4)  # 1 h, 10 h, 100 h and cured herbaceous

    def test_static_models_keep_their_herbaceous_load(self):
        # SH2 is static and has no herbaceous load; its live woody load stays live.
        dead, live = f.particles(f.FUEL_MODELS["SH2"], f.D1L1)
        self.assertEqual(len(dead), 3)
        self.assertEqual(len(live), 1)


class TargetTests(unittest.TestCase):
    def test_flat_targets_at_the_ends_of_the_domain(self):
        expected = {GRASS: (36.5, 235.5), SHRUB: (0.90, 7.42), FOREST: (0.22, 1.24), CROPLAND: (1.42, 16.82)}
        for code, (low, high) in expected.items():
            with self.subTest(code=code):
                self.assertAlmostEqual(f.target_m_per_min(code, 2.0, 0.0), low, delta=0.006 if code != GRASS else 0.06)
                self.assertAlmostEqual(f.target_m_per_min(code, 12.0, 0.0), high, delta=0.006 if code != GRASS else 0.06)

    def test_forest_uses_the_sheltered_reference_stand(self):
        waf = f.waf_sheltered(15.0, 0.5, 0.4)
        self.assertEqual(f.target_m_per_min(FOREST, 6.0, 20.0),
                         f.rothermel_m_per_min(f.FUEL_MODELS["TU1"], 6.0, 20.0, waf))

    def test_grass_doubles_with_every_ten_degrees(self):
        flat = f.target_m_per_min(GRASS, 6.0, 0.0)
        self.assertAlmostEqual(f.target_m_per_min(GRASS, 6.0, 10.0), 2 * flat, places=9)
        self.assertAlmostEqual(f.target_m_per_min(GRASS, 6.0, 20.0), 4 * flat, places=9)

    def test_speed_rises_with_wind_and_slope(self):
        for code in (GRASS, SHRUB, FOREST, CROPLAND):
            for slope in (0.0, 10.0, 20.0):
                speeds = [f.target_m_per_min(code, w, slope) for w in (0, 2, 4, 6, 9, 12, 15)]
                self.assertEqual(speeds, sorted(speeds), (code, slope))
                self.assertEqual(len(set(speeds)), len(speeds), (code, slope))
            for wind in (2.0, 12.0):
                by_slope = [f.target_m_per_min(code, wind, s) for s in (0.0, 10.0, 20.0)]
                self.assertLess(by_slope[0], by_slope[1], (code, wind))
                self.assertLess(by_slope[1], by_slope[2], (code, wind))

    def test_every_class_names_its_reference(self):
        self.assertEqual(sorted(f.REFERENCES), [GRASS, SHRUB, FOREST, CROPLAND])
        self.assertIn("Cheney", f.REFERENCES[GRASS].model)
        self.assertIn("TU1", f.REFERENCES[FOREST].model)

    def test_gr2_is_a_cross_check_for_grass(self):
        waf = f.waf_unsheltered(f.FUEL_MODELS["GR2"].depth_ft)
        self.assertEqual(f.cross_check_gr2(6.0, 0.0), f.rothermel_m_per_min(f.FUEL_MODELS["GR2"], 6.0, 0.0, waf))


if __name__ == "__main__":
    unittest.main()
