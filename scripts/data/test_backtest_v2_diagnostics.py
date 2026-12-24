# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the second calculation of the Kresna back-test v2: made-up grids only."""

import unittest

import backtest_v2_diagnostics as dg
import numpy as np


class Footprint(unittest.TestCase):
    def test_partly_covered_cells_count(self) -> None:
        self.assertEqual(dg.footprint(5.5, 5.5, 2.0, 1.0, (10, 10)), (slice(5, 6), slice(4, 7)))

    def test_a_shared_edge_is_not_an_overlap(self) -> None:
        self.assertEqual(dg.footprint(5.0, 5.0, 2.0, 2.0, (10, 10)), (slice(4, 6), slice(4, 6)))

    def test_the_edge_of_the_grid_cuts_it(self) -> None:
        self.assertEqual(dg.footprint(0.5, 9.5, 4.0, 4.0, (10, 10)), (slice(0, 3), slice(7, 10)))


class Areas(unittest.TestCase):
    def test_jaccard(self) -> None:
        a, b = np.array([True, True, False, False]), np.array([False, True, True, False])
        self.assertAlmostEqual(dg.jaccard(a, b), 1 / 3)

    def test_shares_are_of_the_selected_cells(self) -> None:
        fuel, where = np.array([1, 3, 3, 3, 0]), np.array([True, True, True, True, False])
        got = dg.shares(fuel, where)
        self.assertEqual((got["grass"], got["forest"], got["non_burnable"]), (25.0, 75.0, 0.0))


if __name__ == "__main__":
    unittest.main()
