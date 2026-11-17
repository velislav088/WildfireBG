# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for time_scale.py. Standard library only."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import time_scale as t

ROWS = [
    {"fuel": "grass", "wind_ms": 0.0, "m_per_step": 2.25, "implied_step_s": 339.8},
    {"fuel": "grass", "wind_ms": 3.0, "m_per_step": 7.5, "implied_step_s": 12.0},
    {"fuel": "grass", "wind_ms": 6.0, "m_per_step": 18.0, "implied_step_s": 14.1},
    {"fuel": "grass", "wind_ms": 12.0, "m_per_step": 24.75, "implied_step_s": 10.3},
    {"fuel": "forest", "wind_ms": 0.0, "m_per_step": 9.0},
    {"fuel": "forest", "wind_ms": 12.0, "m_per_step": 15.0},
]


class TimeScaleTests(unittest.TestCase):
    def test_the_calm_row_is_kept_apart_from_the_windy_ones(self):
        windy, calm = t.implied_durations(ROWS)
        self.assertEqual(windy, [12.0, 14.1, 10.3])
        self.assertEqual(calm, 339.8)

    def test_the_scale_is_the_median_in_whole_seconds(self):
        self.assertEqual(t.chosen_scale([12.0, 14.1, 10.3]), 12)
        self.assertEqual(t.chosen_scale([10.0, 20.0]), 15)
        with self.assertRaises(ValueError):
            t.chosen_scale([])

    def test_clock_switches_to_hours_above_ninety_minutes(self):
        self.assertEqual(t.clock(20 * 60), "20 min")
        self.assertEqual(t.clock(80 * 60), "80 min")
        self.assertEqual(t.clock(200 * 60), "3.3 h")

    def test_forest_speed_in_km_per_hour(self):
        # 9 m per step at 12 s per step is 0.75 m/s = 2.7 km/h
        self.assertEqual([round(s, 2) for _, s in t.speeds_kmh(ROWS, "forest", 12)], [2.7, 4.5])

    def test_the_report_quotes_the_app_lengths_and_the_kresna_run(self):
        text = "\n".join(t.report({"rows": ROWS}))
        self.assertIn("12 s per step", text)
        self.assertIn("100 steps = 20 min", text)
        self.assertIn("1000 steps = 3.3 h", text)
        self.assertIn("400 steps: 80 min", text)
        self.assertIn("forest: 2.7 to 4.5 km/h", text)

    def test_the_committed_results_give_twelve_seconds(self):
        import json

        results = json.loads(t.DEFAULT_RESULTS.read_text(encoding="utf-8"))
        windy, _ = t.implied_durations(results["rows"])
        self.assertEqual(t.chosen_scale(windy), 12)


if __name__ == "__main__":
    unittest.main()
