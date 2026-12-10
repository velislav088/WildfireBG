#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for backtest_v2_inputs.py (A2): footprints, cells, the scar test and time zero.

No network. Run: python scripts/data/test_backtest_v2_inputs.py
Exit code 77 means numpy is missing (CTest SKIP_RETURN_CODE).
"""

from __future__ import annotations

import datetime as dt
import sys
import unittest
from pathlib import Path

try:
    import numpy as np
except ImportError:
    print("numpy not installed; skipping")
    sys.exit(77)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backtest_v2_inputs as bi

UTC = dt.UTC
# A 10 x 10 grid of 30 m cells; upper-left corner at (1000, 2000).
GRID = bi.Grid(min_x=1000.0, max_y=2000.0, cell_size_m=30.0, rows=10, cols=10)
# A square scar from x 1000 to 1300 (the whole grid width) and y 1700 to 1850.
SCAR = [[[(1000.0, 1700.0), (1300.0, 1700.0), (1300.0, 1850.0), (1000.0, 1850.0), (1000.0, 1700.0)]]]


def det(x: float, y: float, when: dt.datetime, platform: str = "S-NPP", scan: float = 0.06,
        track: float = 0.06) -> bi.Detection:
    row = {"latitude": "0", "longitude": "0", "scan": str(scan), "track": str(track), "satellite": "N",
           "acq_date": when.date().isoformat(), "acq_time": when.strftime("%H%M").lstrip("0") or "0"}
    return bi.Detection(row=row, time=when, platform=platform, x=x, y=y)


class FootprintTest(unittest.TestCase):
    def test_rectangle_is_centred_and_sized_in_km(self) -> None:
        r = bi.footprint(5000.0, 7000.0, scan_km=0.42, track_km=0.46)
        self.assertEqual(r, bi.Rect(4790.0, 6770.0, 5210.0, 7230.0))
        self.assertAlmostEqual(r.width, 420.0)
        self.assertAlmostEqual(r.height, 460.0)

    def test_cells_whose_centre_is_inside(self) -> None:
        # x 1030..1090 holds the centres 1045 and 1075 (columns 1, 2); y 1910..1970 holds the
        # centres 1955 and 1925 (rows 1, 2).
        block = bi.footprint_block(bi.Rect(1030.0, 1910.0, 1090.0, 1970.0), GRID)
        self.assertEqual(block, bi.Block(1, 2, 1, 2))
        self.assertEqual(block.cells, 4)

    def test_block_is_clipped_to_the_grid(self) -> None:
        block = bi.footprint_block(bi.Rect(900.0, 1900.0, 1100.0, 2100.0), GRID)
        self.assertEqual(block, bi.Block(0, 2, 0, 2))

    def test_block_outside_the_grid_is_none(self) -> None:
        self.assertIsNone(bi.footprint_block(bi.Rect(0.0, 0.0, 100.0, 100.0), GRID))

    def test_small_footprint_takes_the_cell_under_its_centre(self) -> None:
        block = bi.footprint_block(bi.Rect(1031.0, 1951.0, 1039.0, 1959.0), GRID)
        self.assertEqual(block, bi.Block(1, 1, 1, 1))

    def test_hit_needs_probability_at_least_one_half_in_the_block(self) -> None:
        prob = np.zeros((10, 10), dtype=np.float32)
        block = bi.Block(1, 2, 1, 2)
        prob[3, 3] = 0.9
        self.assertFalse(bi.is_hit(prob, block))
        prob[2, 2] = 0.5
        self.assertTrue(bi.is_hit(prob, block))
        prob[2, 2] = 0.49
        self.assertFalse(bi.is_hit(prob, block))

    def test_cell_centre_and_point(self) -> None:
        self.assertEqual(GRID.cell_centre(0, 0), (1015.0, 1985.0))
        self.assertEqual(GRID.cell_of(1015.0, 1985.0), (0, 0))
        self.assertEqual(GRID.cell_of(1299.0, 1701.0), (9, 9))
        self.assertIsNone(GRID.cell_of(1300.5, 1701.0))


class ScarTest(unittest.TestCase):
    def test_inside_has_distance_zero(self) -> None:
        self.assertEqual(bi.distance_to_scar(bi.Rect(1100.0, 1750.0, 1110.0, 1760.0), SCAR), 0.0)

    def test_overlap_without_a_corner_inside_has_distance_zero(self) -> None:
        # A thin rectangle that crosses the scar from south to north.
        self.assertEqual(bi.distance_to_scar(bi.Rect(1100.0, 1600.0, 1110.0, 1950.0), SCAR), 0.0)

    def test_distance_outside(self) -> None:
        self.assertAlmostEqual(bi.distance_to_scar(bi.Rect(1100.0, 1900.0, 1110.0, 1910.0), SCAR), 50.0)
        self.assertAlmostEqual(bi.distance_to_scar(bi.Rect(1400.0, 1950.0, 1410.0, 1960.0), SCAR), 141.4213, places=3)

    def test_hole_is_outside(self) -> None:
        hole = [(1100.0, 1750.0), (1200.0, 1750.0), (1200.0, 1800.0), (1100.0, 1750.0)]
        scar = [[SCAR[0][0], hole]]
        self.assertTrue(bi.point_in_polygon(1050.0, 1720.0, scar[0]))
        self.assertFalse(bi.point_in_polygon(1180.0, 1760.0, scar[0]))


class TimeZeroTest(unittest.TestCase):
    def test_earliest_viirs_pass_near_the_scar(self) -> None:
        t1 = dt.datetime(2017, 8, 24, 10, 51, tzinfo=UTC)
        t0_far = dt.datetime(2017, 8, 24, 1, 9, tzinfo=UTC)
        dets = [
            det(9000.0, 9000.0, t0_far),  # an earlier fire 10 km away: not this fire
            det(1100.0, 1760.0, t1),
            det(1150.0, 1800.0, t1.replace(minute=52)),  # same pass, one minute later
            det(1100.0, 1760.0, dt.datetime(2017, 8, 24, 11, 44, tzinfo=UTC), platform="Aqua"),
        ]
        sel = bi.select_time_zero(dets, SCAR, buffer_m=1000.0)
        self.assertEqual(sel.time, t1)
        self.assertEqual(len(sel.detections), 2)
        self.assertEqual(sel.rejected_earlier, 1)

    def test_modis_does_not_set_time_zero(self) -> None:
        dets = [det(1100.0, 1760.0, dt.datetime(2017, 8, 24, 10, 2, tzinfo=UTC), platform="Terra"),
                det(1100.0, 1760.0, dt.datetime(2017, 8, 24, 10, 51, tzinfo=UTC))]
        self.assertEqual(bi.select_time_zero(dets, SCAR, buffer_m=1000.0).time.minute, 51)

    def test_no_detection_near_the_scar_fails(self) -> None:
        with self.assertRaises(bi.InputsError):
            bi.select_time_zero([det(9000.0, 9000.0, dt.datetime(2017, 8, 24, 1, 9, tzinfo=UTC))], SCAR, 1000.0)

    def test_passes_group_detections_minutes_apart(self) -> None:
        t = dt.datetime(2017, 8, 24, 10, 51, tzinfo=UTC)
        passes = bi.group_detection_passes([det(0, 0, t), det(0, 0, t.replace(minute=53)),
                                            det(0, 0, t.replace(hour=12, minute=31))])
        self.assertEqual([len(p) for p in passes], [2, 1])


class IgnitionTest(unittest.TestCase):
    def test_nearest_burnable_cell(self) -> None:
        fuel = np.full((10, 10), 3, dtype=np.uint8)
        fuel[4, 4] = 0
        centre = GRID.cell_centre(4, 4)
        r, c = bi.nearest_burnable(fuel, GRID, *centre)
        self.assertEqual(abs(r - 4) + abs(c - 4), 1)
        self.assertEqual(bi.nearest_burnable(fuel, GRID, *GRID.cell_centre(2, 3)), (2, 3))

    def test_nearest_burnable_ties_take_the_lowest_row_then_column(self) -> None:
        fuel = np.full((10, 10), 3, dtype=np.uint8)
        fuel[4, 4] = 0
        self.assertEqual(bi.nearest_burnable(fuel, GRID, *GRID.cell_centre(4, 4)), (3, 4))

    def test_no_burnable_cell_fails(self) -> None:
        with self.assertRaises(bi.InputsError):
            bi.nearest_burnable(np.zeros((10, 10), dtype=np.uint8), GRID, 1100.0, 1900.0)

    def test_burnable_cells_in_a_block(self) -> None:
        fuel = np.full((10, 10), 3, dtype=np.uint8)
        fuel[1, 1] = 0
        self.assertEqual(bi.burnable_in(fuel, bi.Block(1, 2, 1, 2)), 3)

    def test_mean_centre(self) -> None:
        dets = [det(1000.0, 2000.0, dt.datetime(2017, 8, 24, tzinfo=UTC)),
                det(1100.0, 1900.0, dt.datetime(2017, 8, 24, tzinfo=UTC))]
        self.assertEqual(bi.mean_centre(dets), (1050.0, 1950.0))


class RunTest(unittest.TestCase):
    def test_steps_and_horizon_minutes(self) -> None:
        self.assertEqual(bi.MAX_STEPS, 28800)
        self.assertEqual(bi.MAX_STEPS * bi.TIME_STEP_S, 48 * 3600)
        t0 = dt.datetime(2017, 8, 24, 10, 51, tzinfo=UTC)
        self.assertEqual(bi.minutes_after(t0, dt.datetime(2017, 8, 24, 12, 31, tzinfo=UTC)), 100)
        self.assertEqual(bi.nearest_step(100), 1000)


if __name__ == "__main__":
    unittest.main()
