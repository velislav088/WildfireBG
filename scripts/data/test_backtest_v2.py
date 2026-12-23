#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for backtest_v2.py (A2): the run list, the scores, the references and the grades.

No network and no engine: rasters are made up. Run: python scripts/data/test_backtest_v2.py
Exit code 77 means numpy or rasterio is missing (CTest SKIP_RETURN_CODE).
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from typing import ClassVar
from unittest import mock

try:
    import numpy as np
    import rasterio
except ImportError:
    print("numpy or rasterio not installed; skipping")
    sys.exit(77)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backtest_v2 as bt
import backtest_v2_inputs as bi
import compare_burned_area as cba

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

    def test_a_margin_of_exactly_one_tenth_counts(self) -> None:
        self.assertEqual(bt.grade_timing(70, 60, 10, 100), "pass")  # 0.7 - 0.6 < 0.1 in floating point

    def test_shape(self) -> None:
        f = Fraction
        self.assertEqual(bt.grade_shape(f(3, 10), f(1, 10), f(2, 10)), "pass")
        self.assertEqual(bt.grade_shape(f(2999, 10000), f(1, 10), f(2, 10)), "inconclusive")
        self.assertEqual(bt.grade_shape(f(35, 100), f(1, 10), f(35, 100)), "inconclusive")
        self.assertEqual(bt.grade_shape(f(3, 20), f(1, 10), f(1, 10)), "inconclusive")
        self.assertEqual(bt.grade_shape(f(149, 1000), f(1, 10), f(1, 10)), "fail")
        self.assertEqual(bt.grade_shape(f(2, 10), f(2, 10), f(1, 10)), "fail")

    def test_overlap_is_exact(self) -> None:
        a = np.array([[True, True, False]])
        self.assertEqual(bt.overlap(a, np.array([[False, True, True]])), Fraction(1, 3))
        self.assertEqual(bt.overlap(a & False, a & False), 0)

    def test_overall(self) -> None:
        self.assertEqual(bt.overall("pass", "pass"), "pass")
        self.assertEqual(bt.overall("pass", "fail"), "fail")
        self.assertEqual(bt.overall("inconclusive", "fail"), "fail")
        self.assertEqual(bt.overall("pass", "inconclusive"), "inconclusive")

    def test_seeds_that_disagree_make_a_score_inconclusive(self) -> None:
        self.assertEqual(bt.over_seeds("pass", ["pass", "pass"]), "pass")
        self.assertEqual(bt.over_seeds("fail", ["fail", "inconclusive"]), "inconclusive")

    def test_seeds_failing_different_scores_do_not_add_up_to_a_fail(self) -> None:
        timing = bt.over_seeds("fail", ["inconclusive", "fail"])
        shape = bt.over_seeds("inconclusive", ["fail", "inconclusive"])
        self.assertEqual(bt.overall(timing, shape), "inconclusive")


class LoadRunTest(unittest.TestCase):
    """A made-up set of rasters: complete, then with one thing wrong at a time."""

    BUILD: ClassVar[dict] = {"device": "cuda", "engine_commit": "abc1234", "registration": "r"}

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.run_ = bt.run_list(INPUTS)[0]
        self.profile = {"driver": "GTiff", "height": 4, "width": 4, "count": 1, "dtype": "float32",
                        "crs": "EPSG:32634", "transform": rasterio.transform.from_origin(0, 120, 30, 30)}
        self.observed = cba.Grid(np.zeros((4, 4)), rasterio.crs.CRS.from_epsg(32634), self.profile["transform"])
        for k, request in enumerate(bt.requests(self.run_, MINUTES)):
            part = self.part(k)
            part.mkdir(parents=True)
            for m in request["horizons_min"]:
                self.write(part / f"burn_probability_{m}min.tif", 0.25)
            self.write(part / "burn_probability.tif", 0.5)
            self.manifest(k, {
                "config_sha256": bt.PINS["config"], "landscape_sha256": INPUTS["landscape"]["manifest_sha256"],
                "request": request, "ensemble_completed": 500, "model_version": "0.4-calibrated", "time_step_s": 6.0,
                "engine_commit": "abc1234", "device": "cuda:test",
                "horizons": [{"minutes": m, "file": f"burn_probability_{m}min.tif"} for m in request["horizons_min"]]})

    def part(self, k: int) -> Path:
        return self.root / "primary" / f"part{k + 1}"

    def write(self, path: Path, value: float) -> None:
        with rasterio.open(path, "w", **self.profile) as f:
            f.write(np.full((4, 4), value, dtype="float32"), 1)

    def manifest(self, k: int, changes: dict) -> None:
        path = self.part(k) / "run_manifest.json"
        old = json.loads(path.read_text()) if path.exists() else {}
        path.write_text(json.dumps({**old, **changes}))

    def load(self):
        return bt.load_run(self.root, self.run_, INPUTS, self.BUILD, self.observed)

    def refused(self) -> None:
        with self.assertRaises((bt.BacktestError, ValueError, OSError)):
            self.load()

    def test_a_complete_run_loads(self) -> None:
        state, final, manifests = self.load()
        self.assertEqual(sorted(state), MINUTES)
        self.assertEqual((float(final.max()), len(manifests)), (0.5, 2))

    def test_a_wrong_record_in_either_part_is_refused(self) -> None:
        good = json.loads((self.part(1) / "run_manifest.json").read_text())
        for change in ({"device": "cpu"}, {"landscape_sha256": bt.PINS["postfire"]}, {"ensemble_completed": 499},
                       {"config_sha256": "0"}, {"engine_commit": "fffffff"}, {"time_step_s": 12.0},
                       {"model_version": "0.3-provisional"}, {"horizons": []},
                       {"request": {**good["request"], "ensemble": {"size": 500, "seed": 43}}}):
            with self.subTest(change=list(change)):
                self.manifest(1, change)
                self.refused()
                self.manifest(1, good)
        self.load()

    def test_bad_rasters_are_refused(self) -> None:
        path = self.part(1) / f"burn_probability_{MINUTES[-1]}min.tif"
        for value in (1.5, float("nan"), 0.75):  # not a probability, not a number, more than at 48 hours
            with self.subTest(value=value):
                self.write(path, value)
                self.refused()
        path.unlink()
        self.refused()

    def test_two_different_finals_are_refused(self) -> None:
        self.write(self.part(1) / "burn_probability.tif", 0.6)
        self.refused()

    def test_a_different_grid_is_refused(self) -> None:
        self.profile["transform"] = rasterio.transform.from_origin(30, 120, 30, 30)
        self.write(self.part(0) / f"burn_probability_{MINUTES[0]}min.tif", 0.25)
        self.refused()

    def test_cpu_difference(self) -> None:
        a = self.load()
        b = ({m: v.copy() for m, v in a[0].items()}, a[1], a[2])
        self.assertEqual(bt.largest_difference(a, b), 0.0)
        b[0][MINUTES[3]][0, 0] += 0.02
        self.assertAlmostEqual(bt.largest_difference(a, b), 0.02, places=6)


class ConfirmTest(unittest.TestCase):
    def confirm(self, second: dict) -> dict:
        first = {"verdict": {"overall": "fail"}, "runs": {"primary": 1}, "provenance": {"cuda": 1, "cpu": 1}}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(bt, "check_frozen", return_value="r"):
            a, b = Path(tmp) / "a.json", Path(tmp) / "b.json"
            a.write_text(json.dumps(first))
            b.write_text(json.dumps({**first, **second}))
            with contextlib.redirect_stdout(io.StringIO()):
                bt.confirm_command(SimpleNamespace(results=a, repeat=b))
            return json.loads(a.read_text())

    def test_an_identical_repeat_keeps_the_verdict(self) -> None:
        out = self.confirm({"provenance": {"cuda": 2, "cpu": 2}})
        self.assertTrue(out["repeat"]["identical"])
        self.assertEqual(out["verdict"], {"overall": "fail"})

    def test_a_different_repeat_withdraws_the_verdict(self) -> None:
        out = self.confirm({"runs": {"primary": 2}})
        self.assertFalse(out["repeat"]["identical"])
        self.assertIsNone(out["verdict"])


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
