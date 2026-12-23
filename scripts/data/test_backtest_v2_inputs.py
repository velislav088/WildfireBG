#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for backtest_v2_inputs.py (A2): footprints, cells and time zero.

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

    def test_cells_that_overlap_the_rectangle(self) -> None:
        # x 1031..1091 touches columns 1, 2 and 3; y 1910..1970 touches rows 1, 2 and (from 1910) no more.
        block = bi.footprint_block(bi.Rect(1031.0, 1910.0, 1091.0, 1970.0), GRID)
        self.assertEqual(block, bi.Block(1, 2, 1, 3))
        self.assertEqual(block.cells, 6)

    def test_a_shared_edge_is_not_an_overlap(self) -> None:
        self.assertEqual(bi.footprint_block(bi.Rect(1030.0, 1910.0, 1090.0, 1970.0), GRID), bi.Block(1, 2, 1, 2))

    def test_block_is_clipped_to_the_grid(self) -> None:
        block = bi.footprint_block(bi.Rect(900.0, 1900.0, 1100.0, 2100.0), GRID)
        self.assertEqual(block, bi.Block(0, 3, 0, 3))

    def test_block_outside_the_grid_is_none(self) -> None:
        self.assertIsNone(bi.footprint_block(bi.Rect(0.0, 0.0, 100.0, 100.0), GRID))

    def test_small_footprint_takes_the_cell_it_is_in(self) -> None:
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


class TimeZeroTest(unittest.TestCase):
    T = dt.datetime(2017, 8, 24, 10, 51, tzinfo=UTC)

    def test_earliest_viirs_pass_inside_the_landscape(self) -> None:
        dets = [
            det(9000.0, 9000.0, self.T.replace(hour=1, minute=9)),  # an earlier fire, outside the tile
            det(1100.0, 1760.0, self.T),
            det(1150.0, 1800.0, self.T.replace(minute=52)),  # same pass, one minute later
            det(1100.0, 1760.0, self.T.replace(hour=11, minute=44), platform="Aqua"),
        ]
        sel = bi.select_time_zero(dets, GRID)
        self.assertEqual(sel.time, self.T)
        self.assertEqual(len(sel.detections), 2)
        self.assertEqual(sel.rejected_earlier, 1)

    def test_modis_does_not_set_time_zero(self) -> None:
        dets = [det(1100.0, 1760.0, self.T.replace(minute=2), platform="Terra"), det(1100.0, 1760.0, self.T)]
        self.assertEqual(bi.select_time_zero(dets, GRID).time.minute, 51)

    def test_no_detection_inside_the_landscape_fails(self) -> None:
        with self.assertRaises(bi.InputsError):
            bi.select_time_zero([det(9000.0, 9000.0, self.T)], GRID)

    def test_the_whole_time_zero_pass_is_never_scored(self) -> None:
        dets = [det(1100.0, 1760.0, self.T), det(1100.0, 1760.0, self.T.replace(minute=52)),
                det(1100.0, 1760.0, self.T.replace(minute=53), platform="Aqua"),
                det(1100.0, 1760.0, self.T.replace(hour=12, minute=31)),
                det(9000.0, 9000.0, self.T.replace(hour=12, minute=31)),
                det(1100.0, 1760.0, self.T + dt.timedelta(hours=49))]
        passes = bi.later_passes(dets, GRID, self.T)
        self.assertEqual([(f[0].platform, len(f), others) for f, others in passes],
                         [("Aqua", 1, 0), ("S-NPP", 1, 1)])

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
