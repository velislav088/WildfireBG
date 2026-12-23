# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the pure parts of calibrate_spread.py. Skipped (exit 77) without numpy or PyYAML."""

import math
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import numpy as np
    import yaml
except ImportError:
    sys.exit(77)

import calibrate_spread as c

WINDS = [2.0, 4.0, 6.0, 9.0, 12.0]


def synthetic_table(burn_steps=100, stalled=lambda base, k: False):
    """A table of S = 6 * base * exp(0.9 k), in cells per step."""
    bases = np.geomspace(1e-5, 0.05, 10)
    ks = np.arange(0.0, 4.01, 0.5)
    speeds = np.array([[math.nan if stalled(b, k) else 6 * b * math.exp(0.9 * k) for k in ks] for b in bases])
    return c.SpeedTable(burn_steps, bases, ks, speeds)


class UnitTests(unittest.TestCase):
    def test_speed_in_cells_per_step_is_the_same_on_every_grid(self):
        self.assertAlmostEqual(c.cells_per_step(300.0), 1.0)
        self.assertAlmostEqual(c.cells_per_step(36.5), 36.5 * 0.2 / 60)

    def test_burn_steps_floor_and_ladder(self):
        self.assertEqual(c.burn_steps_floor(0.22), 1364)
        self.assertEqual(c.burn_steps_floor(36.5), 9)
        self.assertEqual(c.ladder(9), [9, 18, 36, 72, 144])
        self.assertEqual(c.ladder(20000), [20000, 40000, 80000, 100000])

    def test_counted_points(self):
        self.assertFalse(c.counted(6.0, 300.0))  # above the cutoff
        self.assertFalse(c.counted(15.0, 10.0))  # outside the wind domain
        self.assertFalse(c.counted(0.0, 0.5))
        self.assertTrue(c.counted(2.0, 36.5))
        self.assertTrue(c.counted(12.0, 240.0))

    def test_pass_bound(self):
        self.assertTrue(c.passes([0.1, 0.2, 0.49]))
        self.assertFalse(c.passes([0.1, 0.2, 0.51]))
        self.assertFalse(c.passes([0.3, 0.3, 0.0]))  # median 0.3
        self.assertFalse(c.passes([]))

    def test_relative_error_of_a_stalled_point_is_one(self):
        self.assertEqual(c.relative_error(0.0, 2.0), 1.0)
        self.assertAlmostEqual(c.relative_error(3.0, 2.0), 0.5)


class FrontTests(unittest.TestCase):
    def blank(self):
        return np.zeros((c.PROBE_ROWS, c.PROBE_COLS), dtype=np.float32)

    def test_median_front_is_the_farthest_band_cell_at_one_half(self):
        p = self.blank()
        p[c.IGNITION_ROW + 2, c.IGNITION_COL + 25] = 0.5
        self.assertEqual(c.median_front(p), 25)

    def test_cells_below_one_half_or_outside_the_band_are_ignored(self):
        p = self.blank()
        p[c.IGNITION_ROW, c.IGNITION_COL + 30] = 0.49
        p[c.IGNITION_ROW + 4, c.IGNITION_COL + 40] = 1.0
        p[c.IGNITION_ROW, c.IGNITION_COL + 3] = 1.0
        self.assertEqual(c.median_front(p), 3)
        self.assertEqual(c.median_front(self.blank()), 0)

    def test_speed_is_the_slope_over_the_last_four_horizons(self):
        self.assertAlmostEqual(c.speed_from_fronts([10, 20, 30, 40, 50, 60], [0, 5, 10, 15, 20, 25]), 0.5)

    def test_horizons_at_the_grid_edge_are_dropped(self):
        steps = [100, 200, 300, 400, 500, 600]
        self.assertAlmostEqual(c.speed_from_fronts(steps, [10, 30, 50, 70, 135, 140]), 0.2)

    def test_too_few_horizons_before_the_edge_asks_for_a_shorter_run(self):
        self.assertIsNone(c.speed_from_fronts([100, 200, 300, 400, 500, 600], [10, 136, 140, 140, 140, 140]))

    def test_a_front_under_ten_cells_is_stalled(self):
        self.assertEqual(c.speed_from_fronts([10, 20, 30, 40, 50, 60], [1, 2, 4, 5, 7, 8]), 0.0)

    def test_horizons_follow_the_step_of_the_grid(self):
        self.assertEqual(c.horizon_minutes(0.5, 6.0), [2, 4, 6, 8, 10, 12])
        self.assertEqual(c.horizon_minutes(0.5, 12.0), [4, 8, 12, 16, 20, 24])
        slow = c.horizon_minutes(1e-5, 6.0)
        self.assertEqual(slow[-1] * 60 // 6, 45000)
        self.assertEqual(c.horizon_minutes(5.0, 6.0), [1, 2, 3, 4, 5, 6])  # at least 60 steps
        for m in (c.horizon_minutes(0.37, 6.0), c.horizon_minutes(0.0013, 12.0)):
            self.assertEqual(len(m), 6)
            self.assertEqual(m, sorted(set(m)))


class TableAndFitTests(unittest.TestCase):
    def test_table_axes(self):
        bases, ks = c.table_axes(0.001, 0.01)
        self.assertEqual(len(bases), 10)
        self.assertAlmostEqual(bases[0], 0.001 / (6 * math.e**4) / 2)
        self.assertAlmostEqual(bases[-1], 2 * 0.01 / 6)
        self.assertEqual(list(ks), [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0])
        self.assertEqual(c.table_axes(0.1, 3.0)[0][-1], 0.95)

    def test_interpolation_is_exact_on_the_grid_and_log_linear_between(self):
        t = synthetic_table()
        b = t.bases[3]
        self.assertAlmostEqual(t.predict(b, 1.0), 6 * b * math.exp(0.9))
        mid = math.sqrt(t.bases[3] * t.bases[4])
        self.assertAlmostEqual(t.predict(mid, 1.25), 6 * mid * math.exp(0.9 * 1.25), places=12)
        self.assertIsNone(t.predict(t.bases[0] / 2, 1.0))  # outside the table
        self.assertIsNone(t.predict(b, 4.5))

    def test_a_stalled_cell_makes_its_neighbourhood_stalled(self):
        t = synthetic_table(stalled=lambda base, k: base < 1e-4 and k < 1.0)
        self.assertIsNone(t.predict(t.bases[0], 0.25))
        self.assertIsNotNone(t.predict(t.bases[-1], 0.25))

    def test_the_joint_fit_recovers_known_values(self):
        # Amendment 2: base, wind and slope coefficient together, on flat and slope points.
        t = synthetic_table()
        targets = [(w, deg, 6 * 0.001 * math.exp(0.9 * (0.2 * w + 1.5 * math.tan(math.radians(deg)))))
                   for w in WINDS for deg in (0.0, 10.0, 20.0)]
        base, wc, sc = c.fit_class(t, targets)
        self.assertAlmostEqual(base / 0.001, 1.0, delta=0.02)
        self.assertAlmostEqual(wc, 0.2, delta=0.005)
        self.assertAlmostEqual(sc, 1.5, delta=0.05)

    def test_the_fit_never_rests_on_a_stalled_cell(self):
        t = synthetic_table(stalled=lambda base, k: base < 2e-4)
        # The exact answer (base 1e-4) lies in the stalled part; the fit must stay out of it.
        targets = [(w, 0.0, 6 * 1e-4 * math.exp(0.9 * 0.1 * w)) for w in WINDS]
        base, wc, _sc = c.fit_class(t, targets)
        for w in WINDS:
            self.assertIsNotNone(t.predict(base, wc * w))

    def test_the_objective_is_the_eighth_power_of_the_log_error(self):
        self.assertAlmostEqual(c._cost([2.0, 1.0], [1.0, 1.0]), math.log(2.0) ** 8)
        # A stalled prediction costs more than any finite one in the table's range.
        self.assertGreater(c._cost([None], [1.0]), c._cost([1e-5], [1.0]))

    def test_a_fit_on_a_search_bound_is_flagged(self):
        self.assertEqual(c.fit_bounds(0.2, 1.5), [])
        self.assertEqual(c.fit_bounds(0.4, 1.5), ["wind_coefficient on its upper bound 0.4"])
        self.assertEqual(c.fit_bounds(0.2, 8.0), ["slope_coefficient on its upper bound 8"])
        self.assertEqual(c.fit_bounds(0.0, 0.0), ["wind_coefficient on its lower bound 0",
                                                  "slope_coefficient on its lower bound 0"])


class RunnerPieceTests(unittest.TestCase):
    def test_probe_landscape_is_a_plane_rising_east(self):
        import json
        import struct
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            d = c.write_probe_landscape(Path(tmp) / "probe", 3, 20.0, 60.0)
            manifest = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["cell_size_m"], 60.0)
            raw = (d / "elevation.tif").read_bytes()
            # ADR-0012 subset: pixel data starts at byte 8, float32 little-endian, row-major.
            first_row = struct.unpack_from(f"<{c.PROBE_COLS}f", raw, 8)
            self.assertAlmostEqual(first_row[10], 10 * 60.0 * math.tan(math.radians(20.0)), places=3)
            self.assertEqual((d / "fuel.tif").read_bytes()[8], 3)

    def test_a_downhill_probe_landscape_falls_east_and_stays_positive(self):
        import struct
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            d = c.write_probe_landscape(Path(tmp) / "down", 1, -20.0, 30.0)
            first_row = struct.unpack_from(f"<{c.PROBE_COLS}f", (d / "elevation.tif").read_bytes(), 8)
            self.assertAlmostEqual(first_row[10] - first_row[11], 30.0 * math.tan(math.radians(20.0)), places=3)
            self.assertGreaterEqual(min(first_row), 0.0)

    def test_requests_at_sixty_metres_use_the_twelve_second_step(self):
        r = c.probe_request(6.0, 7, 0.5, 12.0)
        self.assertEqual(r["horizons_min"], [4, 8, 12, 16, 20, 24])
        self.assertEqual(r["max_steps"], 24 * 5)
        self.assertEqual(r["schema_version"], 2)
        self.assertEqual(r["wind"], {"speed_ms": 6.0, "toward_deg": 90.0})

    def test_the_calibrated_config(self):
        text = c.config_yaml({1: (0.02, 0.15, 5.7), 3: (0.0004, 0.12, 1.9)}, {1: 72, 3: 5456})
        config = yaml.safe_load(text)
        self.assertEqual(config["schema_version"], 2)
        self.assertEqual(config["model_version"], "0.4-calibrated")
        self.assertEqual(config["time_basis"], "calibrated-0.4")
        self.assertEqual(config["step_s_per_m"], 0.2)
        self.assertEqual(config["fuel_moisture_fraction"], 1.0)
        self.assertNotIn("slope_coefficient", config)  # one per class (ADR-0029, Amendment 2)
        self.assertEqual(config["calibrated_domain"], {"wind_speed_ms": {"min": 2, "max": 12}, "cell_sizes_m": [30, 60]})
        self.assertEqual(config["fuel_classes"][3], {"name": "forest", "base_ignition": 0.0004, "burn_steps": 5456,
                                                     "wind_coefficient": 0.12, "slope_coefficient": 1.9})
        self.assertEqual(config["fuel_classes"][0]["slope_coefficient"], 0.0)
        self.assertIn("# Rothermel 1972, Scott & Burgan 2005 TU1", text)
        self.assertIn("# Cheney et al. 1998", text)

    def test_a_failed_class_is_reported_as_failed(self):
        row = {"code": 2, "cell_m": 30.0, "wind_ms": 6.0, "slope_deg": 0.0, "target_m_per_min": 3.0,
               "model_m_per_min": 6.0, "error": 1.0, "counted": True, "unreached_share": 0.1}
        results = {"verdicts": c.class_verdicts([row]), "fits": {2: {"burn_steps": 400, "floor": 200, "base": 0.001,
                                                                     "wc": 0.2, "sc": 8.0, "on_bound": ["slope_coefficient on its upper bound 8"]}},
                   "points": [row], "steep": [], "unfitted": [4]}
        text = c.report_markdown(results)
        self.assertIn("**FAILED** for shrub, cropland_low", text)
        self.assertIn("No config", text)
        self.assertIn("slope_coefficient on its upper bound 8", text)

    def test_the_report_lists_downhill_speeds_as_information(self):
        row = {"code": 1, "cell_m": 30.0, "wind_ms": 6.0, "slope_deg": 0.0, "target_m_per_min": 125.0,
               "model_m_per_min": 110.0, "error": 0.12, "counted": True, "unreached_share": 0.0}
        results = {"verdicts": c.class_verdicts([row]), "fits": {1: {"burn_steps": 36, "floor": 9, "base": 0.017,
                                                                     "wc": 0.33, "sc": 5.7, "on_bound": []}},
                   "points": [row], "steep": [], "unfitted": [],
                   "downhill": [{"code": 1, "wind_ms": 6.0, "slope_deg": -10.0, "model_m_per_min": 55.0,
                                 "flat_m_per_min": 110.0, "unreached_share": 0.25}]}
        text = c.report_markdown(results)
        self.assertIn("## Downhill (reported, not counted)", text)
        self.assertIn("| grass | 6 | -10 | 55.00 | 110.00 | 0.50 | 25 % |", text)

    def test_a_boundary_crossed_too_fast_to_time_is_not_reported_as_not_crossed(self):
        row = {"code": 1, "cell_m": 30.0, "wind_ms": 6.0, "slope_deg": 0.0, "target_m_per_min": 125.0,
               "model_m_per_min": 110.0, "error": 0.12, "counted": True, "unreached_share": 0.0}
        base = {"verdicts": c.class_verdicts([row]), "fits": {1: {"burn_steps": 36, "floor": 9, "base": 0.017,
                                                                  "wc": 0.33, "sc": 5.7, "on_bound": []}},
                "points": [row], "steep": [], "unfitted": []}
        edge = c.EDGE_FRONT + 5
        fast = {"from": 3, "to": 1, "fronts": [1, 3, 5, 115, edge, edge], "steps": [1, 2, 3, 4, 5, 6],
                "crossing_share": 0.97, "uniform_m_per_min": 118.45, "speed_after_m_per_min": None}
        text = c.report_markdown({**base, "boundaries": [fast]})
        self.assertIn("| forest | grass | 97 % | crossed, too fast to time between samples | 118.45 |", text)
        stalled = {**fast, "fronts": [1, 2, 3, 4, 5, 6], "crossing_share": 0.0}
        text = c.report_markdown({**base, "boundaries": [stalled]})
        self.assertIn("| forest | grass | 0 % | median front did not cross | 118.45 |", text)

    def test_the_cache_key_changes_with_the_engine_and_the_landscape(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            engine = t / "engine"
            engine.write_bytes(b"one build")
            land = c.write_probe_landscape(t / "land", 1, 0.0, 30.0)
            key = c.Prober(str(engine), "cpu", t / "work").cache_key("config", {"seed": 1}, land)
            self.assertEqual(key, c.Prober(str(engine), "cpu", t / "work").cache_key("config", {"seed": 1}, land))
            engine.write_bytes(b"another build")
            rebuilt = c.Prober(str(engine), "cpu", t / "work").cache_key("config", {"seed": 1}, land)
            self.assertNotEqual(key, rebuilt)
            (land / "fuel.tif").write_bytes(b"other fuel")
            relandscaped = c.Prober(str(engine), "cpu", t / "work").cache_key("config", {"seed": 1}, land)
            self.assertNotEqual(rebuilt, relandscaped)

    def test_the_reach_statistic_is_not_called_extinction(self):
        row = {"code": 1, "cell_m": 30.0, "wind_ms": 6.0, "slope_deg": 0.0, "target_m_per_min": 125.0,
               "model_m_per_min": 110.0, "error": 0.12, "counted": True, "unreached_share": 0.0}
        text = c.report_markdown({"verdicts": c.class_verdicts([row]),
                                  "fits": {1: {"burn_steps": 36, "floor": 9, "base": 0.017, "wc": 0.33, "sc": 5.7,
                                               "on_bound": []}},
                                  "points": [row], "steep": [], "unfitted": []})
        self.assertNotIn("died out", text)
        self.assertIn("not a member extinction fraction", text)

    def test_the_limitations_name_the_conditions_and_the_thin_slope_points(self):
        def point(slope, wind, counted=True, cell=30.0):
            return {"code": 1, "cell_m": cell, "wind_ms": wind, "slope_deg": slope, "target_m_per_min": 125.0,
                    "model_m_per_min": 110.0, "error": 0.12, "counted": counted, "unreached_share": 0.0,
                    **({} if counted else {"why_not": "above the cutoff"})}

        rows = [point(0.0, 6.0), point(10.0, 2.0), point(10.0, 4.0), point(20.0, 2.0), point(20.0, 12.0, False),
                point(10.0, 6.0, cell=60.0)]
        text = c.report_markdown({"verdicts": c.class_verdicts(rows),
                                  "fits": {1: {"burn_steps": 36, "floor": 9, "base": 0.017, "wc": 0.33, "sc": 5.7,
                                               "on_bound": []}},
                                  "points": rows, "steep": [], "unfitted": []})
        limits = text.split("## Limitations", 1)[1]
        self.assertIn("uniform fuel, uniform slope and a steady wind", limits)
        self.assertIn("reference stand", limits)
        self.assertIn("The grass slope coefficient rests on 3 counted upslope points on the 30 m grid: 10° at 2 m/s, "
                      "10° at 4 m/s, 20° at 2 m/s.", limits)

    def test_boundary_landscape_splits_the_fuel_past_the_boundary(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            d = c.write_boundary_landscape(Path(tmp) / "b", 1, 3, 30.0)
            raw = (d / "fuel.tif").read_bytes()
            row = raw[8:8 + c.PROBE_COLS]
            edge = c.IGNITION_COL + c.BOUNDARY_OFFSET
            self.assertEqual((row[edge], row[edge + 1]), (1, 3))
            self.assertEqual(set(row[:edge + 1]), {1})

    def test_boundary_summary(self):
        beyond = c.BOUNDARY_OFFSET + 5
        s = c.boundary_summary([100, 200, 300, 400], [5, beyond, beyond + 10, beyond + 20], 0.8)
        self.assertEqual(s["crossing_share"], 0.8)
        self.assertAlmostEqual(s["speed_after_cells_per_step"], 0.1)
        self.assertIsNone(c.boundary_summary([100, 200], [5, 8], 0.1)["speed_after_cells_per_step"])

    def test_a_point_above_the_cutoff_is_listed_but_not_counted(self):
        points = c.sweep_targets(1)
        steep = next(p for p in points if p["slope_deg"] == 20.0 and p["wind_ms"] == 12.0)
        self.assertFalse(steep["counted"])
        self.assertEqual(steep["why_not"], "above the 240 m/min cutoff")
        self.assertIn("gr2_m_per_min", steep)
        self.assertEqual(len(points), 21)


    def run_main_with_fake_engine(self, classes: str) -> tuple[bool, str]:
        """main() with every engine call faked and every class passing; whether it wrote the config."""
        def calibrate(prober, code, points, log):
            log[code] = {"floor": 10}
            return {"burn_steps": 36, "base": 0.01, "wc": 0.3, "sc": 2.0, "table": synthetic_table()}

        def verify(prober, config, points):
            return [{"code": code, "cell_m": cell, "wind_ms": 6.0, "slope_deg": 0.0, "target_m_per_min": 3.0,
                     "model_m_per_min": 3.0, "error": 0.0, "counted": True, "unreached_share": 0.0}
                    for code in points for cell in c.CELL_SIZES]

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(c, "Prober"), mock.patch.object(c, "calibrate_class", calibrate), \
                mock.patch.object(c, "verify_all", verify), mock.patch.object(c, "downhill", lambda *a: []), \
                mock.patch.object(c, "BOUNDARY_PAIRS", ()):
            out = Path(tmp)
            code = c.main(["--engine", "x", "--work", tmp, "--classes", classes,
                           "--out-config", str(out / "config.yaml"), "--out-doc", str(out / "calibration.md"),
                           "--out-json", str(out / "results.json")])
            self.assertEqual(code, 0)
            return (out / "config.yaml").exists(), (out / "calibration.md").read_text(encoding="utf-8")

    def test_a_run_over_some_classes_writes_no_config(self):
        # The default output is the live config; one without every class breaks landscapes holding the others.
        written, report = self.run_main_with_fake_engine("1")
        self.assertFalse(written)
        self.assertIn("calibrated only grass, so no config was written", report)

    def test_a_run_over_every_class_writes_the_config(self):
        written, report = self.run_main_with_fake_engine("1,2,3,4")
        self.assertTrue(written)
        self.assertIn("The config is", report)


if __name__ == "__main__":
    unittest.main()
