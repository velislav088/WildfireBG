#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for fetch_overpasses.py (A2): CMR granules, swath coverage and the previous overpass.

No network. Run: python scripts/data/test_fetch_overpasses.py
Standard library only.
"""

from __future__ import annotations

import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_overpasses as fo

UTC = dt.UTC

# A real VNP14IMG granule that covers the Kresna fire (CMR, 24 August 2017).
GRANULE = {
    "producer_granule_id": "VNP14IMG.A2017236.1048.002.2024075015024",
    "title": "VNP14IMG.A2017236.1048.002.2024075015024",
    "time_start": "2017-08-24T10:48:00.000Z",
    "time_end": "2017-08-24T10:54:00.000Z",
    "day_night_flag": "DAY",
    "polygons": [[("48.643898 33.0187073 55.4494743 -11.5242271 34.6931305 -11.9700794 "
                  "29.7372017 20.2307224 48.643898 33.0187073")]],
}


def t(day: int, hh: int, mm: int) -> dt.datetime:
    return dt.datetime(2017, 8, day, hh, mm, tzinfo=UTC)


def granule_pass(platform: str, start: dt.datetime, minutes: int = 6, covers_kresna: bool = True) -> fo.Granule:
    ring = ([(40.0, 20.0), (40.0, 26.0), (44.0, 26.0), (44.0, 20.0), (40.0, 20.0)] if covers_kresna
            else [(50.0, 20.0), (50.0, 26.0), (54.0, 26.0), (54.0, 20.0), (50.0, 20.0)])
    return fo.Granule(platform, "x", start, start + dt.timedelta(minutes=minutes), "DAY", [ring])


class UrlTest(unittest.TestCase):
    def test_granule_url(self) -> None:
        url = fo.granules_url("VNP14IMG", "002", (22.9, 41.6, 23.4, 42.0), t(23, 0, 0), t(26, 12, 0))
        self.assertEqual(
            url,
            "https://cmr.earthdata.nasa.gov/search/granules.json?short_name=VNP14IMG&version=002"
            "&bounding_box=22.9%2C41.6%2C23.4%2C42&temporal=2017-08-23T00%3A00%3A00Z%2C2017-08-26T12%3A00%3A00Z"
            "&page_size=2000&sort_key=start_date",
        )

    def test_collections_are_the_fire_products(self) -> None:
        self.assertEqual(fo.COLLECTIONS["S-NPP"], ("VNP14IMG", "002"))
        self.assertEqual(fo.COLLECTIONS["Terra"], ("MOD14", "061"))
        self.assertEqual(fo.COLLECTIONS["Aqua"], ("MYD14", "061"))


class ParseTest(unittest.TestCase):
    def test_parse_granule(self) -> None:
        (g,) = fo.parse_granules({"feed": {"entry": [GRANULE]}}, "S-NPP")
        self.assertEqual(g.platform, "S-NPP")
        self.assertEqual(g.start, t(24, 10, 48))
        self.assertEqual(g.end, t(24, 10, 54))
        self.assertEqual(g.day_night, "DAY")
        self.assertEqual(g.polygons[0][0], (48.643898, 33.0187073))
        self.assertEqual(len(g.polygons[0]), 5)

    def test_granule_without_polygon_fails(self) -> None:
        with self.assertRaises(fo.OverpassError):
            fo.parse_granules({"feed": {"entry": [dict(GRANULE, polygons=[])]}}, "S-NPP")

    def test_a_full_page_fails(self) -> None:
        with self.assertRaises(fo.OverpassError):
            fo.check_complete(entries=2000, hits=2001)
        fo.check_complete(entries=34, hits=34)

    def test_round_trip_through_json(self) -> None:
        (g,) = fo.parse_granules({"feed": {"entry": [GRANULE]}}, "S-NPP")
        self.assertEqual(fo.granule_from_json(fo.granule_to_json(g)), g)


class CoverageTest(unittest.TestCase):
    def test_real_granule_covers_the_fire(self) -> None:
        (g,) = fo.parse_granules({"feed": {"entry": [GRANULE]}}, "S-NPP")
        self.assertTrue(fo.covers(g.polygons[0], 41.81, 23.18))
        self.assertFalse(fo.covers(g.polygons[0], 41.81, 40.0))
        self.assertFalse(fo.covers(g.polygons[0], 60.0, 23.18))

    def test_far_side_of_the_earth_is_not_covered(self) -> None:
        ring = [(40.0, 20.0), (40.0, 26.0), (44.0, 26.0), (44.0, 20.0), (40.0, 20.0)]
        self.assertTrue(fo.covers(ring, 42.0, 23.0))
        self.assertFalse(fo.covers(ring, -42.0, 203.0))

    def test_edges_are_great_circles(self) -> None:
        # A long east-west edge at 60 N bulges north as a great circle: 60.5 N at its middle is
        # inside the polygon, though it is north of both end points.
        ring = [(50.0, 0.0), (60.0, 0.0), (60.0, 40.0), (50.0, 40.0), (50.0, 0.0)]
        self.assertTrue(fo.covers(ring, 60.5, 20.0))
        self.assertFalse(fo.covers(ring, 63.0, 20.0))


class PassTest(unittest.TestCase):
    def test_consecutive_granules_of_one_orbit_are_one_pass(self) -> None:
        passes = fo.group_passes([granule_pass("S-NPP", t(24, 10, 42)), granule_pass("S-NPP", t(24, 10, 48)),
                                  granule_pass("S-NPP", t(24, 12, 30))])
        self.assertEqual([(p.platform, p.start, p.end) for p in passes],
                         [("S-NPP", t(24, 10, 42), t(24, 10, 54)), ("S-NPP", t(24, 12, 30), t(24, 12, 36))])

    def test_passes_of_two_satellites_stay_apart(self) -> None:
        passes = fo.group_passes([granule_pass("Aqua", t(24, 11, 40), 5), granule_pass("S-NPP", t(24, 11, 42))])
        self.assertEqual(sorted(p.platform for p in passes), ["Aqua", "S-NPP"])

    def test_previous_pass_skips_the_detection_s_own_pass(self) -> None:
        passes = fo.group_passes([
            granule_pass("Terra", t(24, 10, 0), 5),
            granule_pass("S-NPP", t(24, 10, 48)),
            granule_pass("S-NPP", t(24, 12, 30)),
            granule_pass("Aqua", t(24, 12, 20), 5, covers_kresna=False),  # does not see the place
        ])
        prev = fo.previous_pass(passes, 41.8, 23.18, t(24, 12, 31), "S-NPP")
        self.assertEqual((prev.platform, prev.start), ("S-NPP", t(24, 10, 48)))
        self.assertEqual(fo.gap_minutes(prev, t(24, 12, 31), 41.8, 23.18), 100.0)  # 12:31 minus 10:51, the pass middle

    def test_another_satellite_minutes_earlier_counts(self) -> None:
        passes = fo.group_passes([granule_pass("S-NPP", t(24, 10, 48)), granule_pass("Aqua", t(24, 12, 20), 5),
                                  granule_pass("S-NPP", t(24, 12, 30))])
        prev = fo.previous_pass(passes, 41.8, 23.18, t(24, 12, 31), "S-NPP")
        self.assertEqual(prev.platform, "Aqua")
        self.assertEqual(fo.gap_minutes(prev, t(24, 12, 31), 41.8, 23.18), 8.5)  # 12:31 minus 12:22:30

    def test_a_pass_after_the_detection_does_not_count(self) -> None:
        passes = fo.group_passes([granule_pass("S-NPP", t(24, 10, 48)), granule_pass("Aqua", t(24, 11, 40), 5)])
        prev = fo.previous_pass(passes, 41.8, 23.18, t(24, 11, 0), "Terra")
        self.assertEqual(prev.platform, "S-NPP")

    def test_no_earlier_pass(self) -> None:
        passes = fo.group_passes([granule_pass("S-NPP", t(24, 10, 48))])
        self.assertIsNone(fo.previous_pass(passes, 41.8, 23.18, t(24, 10, 51), "S-NPP"))

    def test_firms_satellite_codes(self) -> None:
        self.assertEqual(fo.platform_of({"satellite": "N", "instrument": "VIIRS"}), "S-NPP")
        self.assertEqual(fo.platform_of({"satellite": "Terra", "instrument": "MODIS"}), "Terra")
        self.assertEqual(fo.platform_of({"satellite": "Aqua", "instrument": "MODIS"}), "Aqua")
        with self.assertRaises(fo.OverpassError):
            fo.platform_of({"satellite": "1", "instrument": "VIIRS"})


if __name__ == "__main__":
    unittest.main()
