# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the pure parts of plausibility.py. Skipped (exit 77) without numpy or PyYAML."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import numpy  # noqa: F401
    import yaml  # noqa: F401
except ImportError:
    sys.exit(77)

import plausibility as p


class PlausibilityTests(unittest.TestCase):
    def test_calm_grass_value_from_the_published_formula(self):
        # (0.054 + 0.269 * 0) * exp(-0.108 * 7.575) * 1.0 km/h, at 30 C, 30 % RH, 100 % cured
        moisture = 9.58 - 0.205 * 30 + 0.138 * 30
        phi_c = 1.036 / (1 + 103.989 * math.exp(-0.0996 * 80))
        expected = 0.054 * math.exp(-0.108 * moisture) * phi_c * 1000 / 60
        self.assertAlmostEqual(p.cheney_head_fire_m_per_min(0.0), expected)

    def test_published_rate_grows_with_wind_and_is_continuous_at_5_kmh(self):
        rates = [p.cheney_head_fire_m_per_min(w) for w in (0, 1, 3, 6, 12)]
        self.assertEqual(rates, sorted(rates))
        just_below = p.cheney_head_fire_m_per_min(4.999 / 3.6)
        just_above = p.cheney_head_fire_m_per_min(5.001 / 3.6)
        self.assertLess(just_above / just_below, 1.5)  # the model has a step here; it is not huge

    def test_step_duration_for_both_config_schemas(self):
        self.assertEqual(p.step_s({"schema_version": 1, "time_step_s": 12}), 12)
        self.assertEqual(p.step_s({"schema_version": 2, "step_s_per_m": 0.2}), 0.2 * 30)


if __name__ == "__main__":
    unittest.main()
