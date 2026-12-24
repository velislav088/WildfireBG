#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for fetch_era5_wind.py (A2): the Open-Meteo request, the direction flip and the hour-to-entry
rule of ADR-0029, item 19. No network.

Run: python scripts/data/test_fetch_era5_wind.py
Standard library only.
"""

from __future__ import annotations

import datetime as dt
import sys
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_era5_wind as fw

UTC = dt.UTC


def payload(start: str, speeds: list[float], directions: list[float]) -> dict:
    t0 = dt.datetime.fromisoformat(start)
    times = [(t0 + dt.timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(len(speeds))]
    return {
        "latitude": 41.75, "longitude": 23.25, "generationtime_ms": 0.07, "utc_offset_seconds": 0,
        "timezone": "GMT", "timezone_abbreviation": "GMT", "elevation": 575.0,
        "hourly_units": {"time": "iso8601", "wind_speed_10m": "m/s", "wind_direction_10m": "°"},
        "hourly": {"time": times, "wind_speed_10m": speeds, "wind_direction_10m": directions},
    }


def hours(n: int, start: dt.datetime) -> list[fw.Hour]:
    return [fw.Hour(start + dt.timedelta(hours=i), 1.0 + i, float(i % 360)) for i in range(n)]


class UrlTest(unittest.TestCase):
    def test_asks_for_era5_in_ms_and_utc(self) -> None:
        url = fw.archive_url(41.81, 23.18, dt.date(2017, 8, 24), dt.date(2017, 8, 26))
        parts = urlsplit(url)
        base = f"{parts.scheme}://{parts.netloc}{parts.path}"
        self.assertEqual(base, "https://archive-api.open-meteo.com/v1/archive")
        q = {k: v[0] for k, v in parse_qs(parts.query).items()}
        self.assertEqual(q["models"], "era5")
        self.assertEqual(q["wind_speed_unit"], "ms")
        self.assertEqual(q["timezone"], "GMT")
        self.assertEqual(q["hourly"], "wind_speed_10m,wind_direction_10m")
        self.assertEqual((q["latitude"], q["longitude"]), ("41.81", "23.18"))
        self.assertEqual((q["start_date"], q["end_date"]), ("2017-08-24", "2017-08-26"))


class ParseTest(unittest.TestCase):
    def test_parses_utc_hours(self) -> None:
        out = fw.parse_hourly(payload("2017-08-24T00:00", [3.2, 4.0], [10.0, 350.0]))
        self.assertEqual(out[0], fw.Hour(dt.datetime(2017, 8, 24, 0, tzinfo=UTC), 3.2, 10.0))
        self.assertEqual(out[1].time, dt.datetime(2017, 8, 24, 1, tzinfo=UTC))

    def test_wrong_units_fail(self) -> None:
        p = payload("2017-08-24T00:00", [3.2], [10.0])
        p["hourly_units"]["wind_speed_10m"] = "km/h"
        with self.assertRaises(fw.WindError):
            fw.parse_hourly(p)

    def test_local_time_fails(self) -> None:
        p = payload("2017-08-24T00:00", [3.2], [10.0])
        p["utc_offset_seconds"] = 10800
        with self.assertRaises(fw.WindError):
            fw.parse_hourly(p)

    def test_missing_value_fails(self) -> None:
        with self.assertRaises(fw.WindError):
            fw.parse_hourly(payload("2017-08-24T00:00", [3.2, None], [10.0, 20.0]))

    def test_gap_in_hours_fails(self) -> None:
        p = payload("2017-08-24T00:00", [3.2, 4.0], [10.0, 20.0])
        p["hourly"]["time"][1] = "2017-08-24T02:00"
        with self.assertRaises(fw.WindError):
            fw.parse_hourly(p)

    def test_canonical_form_drops_the_timing_field(self) -> None:
        a = payload("2017-08-24T00:00", [3.2], [10.0])
        b = dict(a, generationtime_ms=99.0)
        self.assertEqual(fw.canonical_bytes(a), fw.canonical_bytes(b))


class DirectionTest(unittest.TestCase):
    def test_from_becomes_toward(self) -> None:
        self.assertEqual(fw.toward_deg(0.0), 180.0)
        self.assertEqual(fw.toward_deg(90.0), 270.0)
        self.assertEqual(fw.toward_deg(180.0), 0.0)
        self.assertEqual(fw.toward_deg(270.0), 90.0)
        self.assertEqual(fw.toward_deg(359.0), 179.0)
        self.assertEqual(fw.toward_deg(360.0), 180.0)

    def test_result_is_in_the_engine_range(self) -> None:
        for d in range(0, 361, 7):
            self.assertTrue(0.0 <= fw.toward_deg(float(d)) < 360.0)


class SeriesTest(unittest.TestCase):
    def test_time_zero_inside_an_hour_gives_49_entries(self) -> None:
        t0 = dt.datetime(2017, 8, 24, 10, 51, tzinfo=UTC)
        series = fw.wind_series(hours(72, dt.datetime(2017, 8, 24, 0, tzinfo=UTC)), t0, 2880)
        self.assertEqual(len(series), 49)
        self.assertEqual(series[0]["from_min"], 0)
        self.assertEqual(series[1]["from_min"], 9)  # 11:00 is 9 minutes after 10:51
        self.assertEqual(series[2]["from_min"], 69)
        self.assertEqual(series[-1]["from_min"], 2829)  # 26 August 10:00, still before 10:51
        self.assertEqual(series[0]["speed_ms"], 11.0)  # the 10:00 value holds at time zero
        self.assertEqual(series[0]["toward_deg"], 190.0)  # from 10 degrees

    def test_time_zero_on_the_hour_gives_48_entries(self) -> None:
        t0 = dt.datetime(2017, 8, 24, 10, 0, tzinfo=UTC)
        series = fw.wind_series(hours(72, dt.datetime(2017, 8, 24, 0, tzinfo=UTC)), t0, 2880)
        self.assertEqual(len(series), 48)
        self.assertEqual([e["from_min"] for e in series[:3]], [0, 60, 120])
        self.assertEqual(series[-1]["from_min"], 2820)  # 2880 would be the end of the run, not an entry

    def test_entries_follow_the_engine_rules(self) -> None:
        t0 = dt.datetime(2017, 8, 24, 10, 51, tzinfo=UTC)
        series = fw.wind_series(hours(72, dt.datetime(2017, 8, 24, 0, tzinfo=UTC)), t0, 2880)
        starts = [e["from_min"] for e in series]
        self.assertEqual(starts, sorted(set(starts)))
        self.assertTrue(all(isinstance(m, int) and 0 <= m < 2880 for m in starts))
        self.assertEqual(set(series[0]), {"from_min", "speed_ms", "toward_deg"})

    def test_missing_hours_fail(self) -> None:
        t0 = dt.datetime(2017, 8, 24, 10, 51, tzinfo=UTC)
        with self.assertRaises(fw.WindError):
            fw.wind_series(hours(30, dt.datetime(2017, 8, 24, 0, tzinfo=UTC)), t0, 2880)
        with self.assertRaises(fw.WindError):  # the hour that holds time zero is missing
            fw.wind_series(hours(72, dt.datetime(2017, 8, 24, 11, tzinfo=UTC)), t0, 2880)

    def test_request_fragment(self) -> None:
        t0 = dt.datetime(2017, 8, 24, 10, 51, tzinfo=UTC)
        series = fw.wind_series(hours(72, dt.datetime(2017, 8, 24, 0, tzinfo=UTC)), t0, 2880)
        self.assertEqual(fw.request_fragment(series), {"wind_series": series})

    def test_outside_domain_entries_are_counted(self) -> None:
        series = [{"from_min": 0, "speed_ms": 1.5, "toward_deg": 0.0},
                  {"from_min": 60, "speed_ms": 5.0, "toward_deg": 0.0},
                  {"from_min": 120, "speed_ms": 12.5, "toward_deg": 0.0}]
        self.assertEqual(fw.outside_domain(series, 2.0, 12.0), 2)


if __name__ == "__main__":
    unittest.main()
