#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for backtest_v2.py (A2): the run list, the scores, the references and the grades.

No network and no engine: rasters are made up. Run: python scripts/data/test_backtest_v2.py
Exit code 77 means numpy or rasterio is missing (CTest SKIP_RETURN_CODE).
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import numpy as np
    import rasterio  # noqa: F401 - compare_burned_area needs it
except ImportError:
    print("numpy or rasterio not installed; skipping")
    sys.exit(77)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backtest_v2 as bt
import backtest_v2_inputs as bi

INPUTS = json.loads(bi.DEFAULTS["out"].read_text(encoding="utf-8"))
MINUTES = bt.pass_minutes(INPUTS)


class RunListTest(unittest.TestCase):
    def setUp(self) -> None:
        self.runs = bt.run_list(INPUTS)
        self.by_name = {r.name: r for r in self.runs}

    def test_the_fifteen_runs(self) -> None:
        self.assertEqual([r.name for r in self.runs],
                         ["primary", "seed-43", "seed-44"] + [f"ignition-{i:02d}" for i in range(1, 11)]
                         + ["fuels-2019", "calm"])
        self.assertTrue(all(r.members == 500 for r in self.runs))

    def test_primary(self) -> None:
        p = self.by_name["primary"]
        self.assertEqual((p.row, p.col, p.seed, p.landscape), (194, 337, 42, "prefire"))
        self.assertEqual(p.wind, {"wind_series": INPUTS["wind"]["wind_series"]})

    def test_only_the_named_input_changes(self) -> None:
        p = self.by_name["primary"]
        for name in ("seed-43", "seed-44", "fuels-2019", "calm"):
            self.assertEqual((self.by_name[name].row, self.by_name[name].col), (p.row, p.col))
        self.assertEqual(self.by_name["fuels-2019"].landscape, "postfire")
        self.assertEqual(self.by_name["fuels-2019"].seed, 42)
        self.assertEqual(self.by_name["calm"].wind, {"wind": {"speed_ms": 0.0, "toward_deg": 0.0}})
        ignitions = [self.by_name[f"ignition-{i:02d}"] for i in range(1, 11)]
        self.assertEqual([r.seed for r in ignitions], list(range(101, 111)))
        self.assertEqual(len({(r.row, r.col) for r in ignitions}), 10)

    def test_requests_cover_every_pass_with_at_most_six_horizons(self) -> None:
        requests = bt.requests(self.by_name["primary"], MINUTES)
        self.assertEqual([len(r["horizons_min"]) for r in requests], [6, 6])
        self.assertEqual([m for r in requests for m in r["horizons_min"]], MINUTES)
        for r in requests:
            self.assertEqual(r["schema_version"], 2)
            self.assertEqual(r["max_steps"], 28800)
            self.assertEqual(r["ensemble"], {"size": 500, "seed": 42})
            self.assertEqual({k: v for k, v in r.items() if k != "horizons_min"},
                             {k: v for k, v in requests[0].items() if k != "horizons_min"})

    def test_the_pass_minutes(self) -> None:
        self.assertEqual(MINUTES, [53, 100, 521, 619, 838, 1338, 1421, 1438, 1521, 2004, 2255, 2259])


class ReferenceTest(unittest.TestCase):
    def test_disc_has_the_asked_number_of_cells_and_is_centred(self) -> None:
        disc = bt.disc((9, 9), 4, 4, 5)
        self.assertEqual(int(disc.sum()), 5)
        self.assertTrue(disc[4, 4] and disc[3, 4] and disc[5, 4] and disc[4, 3] and disc[4, 5])

    def test_disc_ties_take_the_lowest_row_then_column(self) -> None:
        disc = bt.disc((9, 9), 4, 4, 2)
        self.assertTrue(disc[4, 4] and disc[3, 4])

    def test_empty_disc(self) -> None:
        self.assertEqual(int(bt.disc((9, 9), 4, 4, 0).sum()), 0)

    def test_combined_is_the_chance_that_any_start_burns_the_cell(self) -> None:
        a, b = np.array([[0.5, 0.0]]), np.array([[0.5, 0.2]])
        np.testing.assert_allclose(bt.combined([a, b]), [[0.75, 0.2]])


class ScoreTest(unittest.TestCase):
    def test_pooled_hits_over_all_passes(self) -> None:
        early, late = np.zeros((6, 6)), np.zeros((6, 6))
        early[0, 0] = 1.0
        late[0:2, 0:2] = 0.5
        passes = [bt.Pass(10, [bi.Block(0, 0, 0, 0), bi.Block(1, 1, 1, 1)]),
                  bt.Pass(20, [bi.Block(1, 2, 1, 2), bi.Block(4, 5, 4, 5)])]
        self.assertEqual(bt.pass_hits(passes, {10: early, 20: late}), [1, 1])

    def test_a_footprint_off_the_grid_is_a_miss(self) -> None:
        self.assertEqual(bt.pass_hits([bt.Pass(10, [None])], {10: np.ones((3, 3))}), [0])


class GradeTest(unittest.TestCase):
    def test_timing(self) -> None:
        self.assertEqual(bt.grade_timing(48, 38, 47, 96), "pass")
        self.assertEqual(bt.grade_timing(47, 30, 40, 96), "inconclusive")  # below one half
        self.assertEqual(bt.grade_timing(60, 51, 40, 96), "inconclusive")  # less than 0.10 above "no spread"
        self.assertEqual(bt.grade_timing(60, 30, 60, 96), "inconclusive")  # a circle does as well
        self.assertEqual(bt.grade_timing(23, 10, 10, 96), "fail")  # below one quarter
        self.assertEqual(bt.grade_timing(24, 10, 10, 96), "inconclusive")
        self.assertEqual(bt.grade_timing(60, 60, 10, 96), "fail")  # no better than no spread

    def test_shape(self) -> None:
        self.assertEqual(bt.grade_shape(0.30, 0.1, 0.2), "pass")
        self.assertEqual(bt.grade_shape(0.299, 0.1, 0.2), "inconclusive")
        self.assertEqual(bt.grade_shape(0.35, 0.1, 0.35), "inconclusive")
        self.assertEqual(bt.grade_shape(0.149, 0.1, 0.1), "fail")
        self.assertEqual(bt.grade_shape(0.2, 0.2, 0.1), "fail")

    def test_overall(self) -> None:
        self.assertEqual(bt.overall("pass", "pass"), "pass")
        self.assertEqual(bt.overall("pass", "fail"), "fail")
        self.assertEqual(bt.overall("pass", "inconclusive"), "inconclusive")

    def test_seeds_that_disagree_make_the_verdict_inconclusive(self) -> None:
        self.assertEqual(bt.verdict("pass", ["pass", "pass"]), "pass")
        self.assertEqual(bt.verdict("fail", ["fail", "inconclusive"]), "inconclusive")


class PinTest(unittest.TestCase):
    def test_the_inputs_manifest_is_the_pinned_one(self) -> None:
        self.assertEqual(bi.sha256_file(bi.DEFAULTS["out"]), bt.PINS["inputs"])

    def test_a_changed_file_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x"
            path.write_text("x")
            with self.assertRaises(bt.BacktestError):
                bt.check_pin("config", path)


if __name__ == "__main__":
    unittest.main()
