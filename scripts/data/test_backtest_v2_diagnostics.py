# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the second calculation of the Kresna back-test v2: made-up grids only.

Exit code 77 means numpy or rasterio is missing (CTest SKIP_RETURN_CODE).
"""

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import numpy as np
    import rasterio  # noqa: F401
except ImportError:
    print("numpy or rasterio not installed; skipping")
    sys.exit(77)

sys.path.insert(0, str(Path(__file__).resolve().parent))

import backtest_v2_diagnostics as dg


class Footprint(unittest.TestCase):
    def test_partly_covered_cells_count(self) -> None:
        self.assertEqual(dg.footprint(5.5, 5.5, 2.0, 1.0, (10, 10)), (slice(5, 6), slice(4, 7)))

    def test_a_shared_edge_is_not_an_overlap(self) -> None:
        self.assertEqual(dg.footprint(5.0, 5.0, 2.0, 2.0, (10, 10)), (slice(4, 6), slice(4, 6)))

    def test_the_edge_of_the_grid_cuts_it(self) -> None:
        self.assertEqual(dg.footprint(0.5, 9.5, 4.0, 4.0, (10, 10)), (slice(0, 3), slice(7, 10)))


class TimeZero(unittest.TestCase):
    def test_time_zero_is_kept_apart(self) -> None:
        self.assertEqual(dg.split_time_zero({0: ["a"], 53: ["b", "c"]}, {53}), (["a"], {53: ["b", "c"]}))

    def test_a_second_timestamp_of_the_time_zero_overpass_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            dg.split_time_zero({0: ["a"], 1: ["late"], 53: ["b"]}, {53})

    def test_a_missing_overpass_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            dg.split_time_zero({0: ["a"], 53: ["b"]}, {53, 100})


class PinnedRows(unittest.TestCase):
    def test_only_the_pinned_file_is_read(self) -> None:
        data = b"acq_date,acq_time\n2017-08-24,1051\n"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "made_up.csv"
            path.write_bytes(data)
            pin = {path.name: hashlib.sha256(data).hexdigest()}
            self.assertEqual(dg.pinned_rows(path.parent, pin), [{"acq_date": "2017-08-24", "acq_time": "1051"}])
            path.write_bytes(data + b"2017-08-24,1051\n")
            with self.assertRaises(ValueError):
                dg.pinned_rows(path.parent, pin)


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
