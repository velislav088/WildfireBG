#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for fetch_firms.py (A2): day chunks, URLs, key redaction and CSV parsing. No network.

Run: python scripts/data/test_fetch_firms.py
Standard library only.
"""

from __future__ import annotations

import datetime as dt
import io
import os
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_firms as ff

KEY = "0123456789abcdef0123456789abcdef"
HEADER = ("latitude,longitude,bright_ti4,scan,track,acq_date,acq_time,satellite,instrument,confidence,"
          "version,bright_ti5,frp,daynight,type")
CSV = (
    f"{HEADER}\n"
    "41.80871,23.18534,338.29,0.42,0.46,2017-08-24,1051,N,VIIRS,n,2,298.59,4.17,D,0\n"
    "41.77761,22.91115,299.1,0.54,0.42,2017-08-25,49,N,VIIRS,n,2,281.64,1.57,N,0\n"
)


class DayChunkTest(unittest.TestCase):
    def test_ten_days_are_two_chunks_of_five(self) -> None:
        chunks = ff.day_chunks(dt.date(2017, 8, 23), dt.date(2017, 9, 1), 5)
        self.assertEqual(chunks, [(dt.date(2017, 8, 23), 5), (dt.date(2017, 8, 28), 5)])

    def test_last_chunk_is_shorter(self) -> None:
        chunks = ff.day_chunks(dt.date(2017, 8, 23), dt.date(2017, 8, 29), 5)
        self.assertEqual(chunks, [(dt.date(2017, 8, 23), 5), (dt.date(2017, 8, 28), 2)])

    def test_end_before_start_fails(self) -> None:
        with self.assertRaises(ff.FirmsError):
            ff.day_chunks(dt.date(2017, 8, 23), dt.date(2017, 8, 22), 5)


class UrlTest(unittest.TestCase):
    def test_area_url(self) -> None:
        url = ff.area_url(KEY, "VIIRS_SNPP_SP", (22.9, 41.6, 23.4, 42.0), 5, dt.date(2017, 8, 23))
        self.assertEqual(
            url,
            f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{KEY}/VIIRS_SNPP_SP/22.9,41.6,23.4,42/5/2017-08-23",
        )

    def test_saved_url_has_no_key(self) -> None:
        url = ff.area_url(ff.KEY_PLACEHOLDER, "MODIS_SP", (22.9, 41.6, 23.4, 42.0), 5, dt.date(2017, 8, 28))
        self.assertIn("[MAP_KEY]", url)

    def test_only_archive_sources(self) -> None:
        self.assertEqual(set(ff.SOURCES), {"VIIRS_SNPP_SP", "MODIS_SP"})


class RedactTest(unittest.TestCase):
    def test_key_is_removed(self) -> None:
        text = f"HTTP Error 400 for https://x/api/area/csv/{KEY}/MODIS_SP"
        self.assertNotIn(KEY, ff.redact(text, KEY))
        self.assertIn("[MAP_KEY]", ff.redact(text, KEY))

    def test_empty_key_does_not_break_text(self) -> None:
        self.assertEqual(ff.redact("abc", ""), "abc")

    def test_download_errors_never_carry_the_key(self) -> None:
        def boom(url: str, timeout: float) -> bytes:
            raise OSError(f"cannot reach {url}")

        with self.assertRaises(ff.FirmsError) as ctx:
            ff.fetch_chunk(KEY, "MODIS_SP", (22.9, 41.6, 23.4, 42.0), 5, dt.date(2017, 8, 23), opener=boom)
        self.assertNotIn(KEY, str(ctx.exception))
        self.assertIsNone(ctx.exception.__cause__)
        self.assertTrue(ctx.exception.__suppress_context__)

    def test_http_error_bodies_are_not_repeated(self) -> None:
        def opener(url: str, timeout: float) -> bytes:
            raise urllib.error.HTTPError(url, 400, "bad", None, io.BytesIO(b"x" * 290 + url.encode()))

        with self.assertRaises(ff.FirmsError) as caught:
            ff.fetch_chunk("SECRETKEY", "MODIS_SP", ff.DEFAULT_BOX, 5, ff.DEFAULT_START, opener)
        self.assertNotIn("SEC", str(caught.exception))
        self.assertNotIn("xxx", str(caught.exception))

    def test_missing_key_is_an_error(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True), self.assertRaises(ff.FirmsError) as ctx:
            ff.read_key()
        self.assertIn("FIRMS_MAP_KEY", str(ctx.exception))


class ParseTest(unittest.TestCase):
    def test_keeps_every_column(self) -> None:
        header, rows = ff.parse_csv(CSV)
        self.assertEqual(header, HEADER.split(","))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["acq_time"], "1051")
        self.assertEqual(rows[0]["frp"], "4.17")

    def test_error_text_instead_of_csv_fails(self) -> None:
        with self.assertRaises(ff.FirmsError):
            ff.parse_csv("Invalid MAP_KEY.")

    def test_an_unexpected_answer_is_not_repeated(self) -> None:
        with self.assertRaises(ff.FirmsError) as caught:
            ff.parse_csv("Invalid request /api/area/csv/SECRETKEY/VIIRS")
        self.assertNotIn("SECRETKEY", str(caught.exception))

    def test_missing_required_column_fails(self) -> None:
        with self.assertRaises(ff.FirmsError):
            ff.parse_csv("latitude,longitude\n41,23\n")

    def test_short_row_fails(self) -> None:
        with self.assertRaises(ff.FirmsError):
            ff.parse_csv(HEADER + "\n41.8,23.1,300\n")

    def test_box_filter(self) -> None:
        _, rows = ff.parse_csv(CSV)
        kept = ff.in_box(rows, (23.0, 41.7, 23.3, 41.9))
        self.assertEqual([r["longitude"] for r in kept], ["23.18534"])

    def test_merge_sorts_and_drops_duplicates(self) -> None:
        _, rows = ff.parse_csv(CSV)
        merged = ff.merge([rows[::-1], rows[:1]])
        self.assertEqual([r["acq_date"] for r in merged], ["2017-08-24", "2017-08-25"])

    def test_merge_keeps_utc_time_order(self) -> None:
        _, rows = ff.parse_csv(CSV)
        a = dict(rows[0], acq_time="49", latitude="41.1")
        b = dict(rows[0], acq_time="1051", latitude="41.0")
        self.assertEqual([r["acq_time"] for r in ff.merge([[b, a]])], ["49", "1051"])

    def test_written_csv_round_trips(self) -> None:
        header, rows = ff.parse_csv(CSV)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "x.csv"
            ff.write_csv(path, header, rows)
            self.assertEqual(ff.parse_csv(path.read_text(encoding="utf-8")), (header, rows))
            self.assertNotIn(b"\r\n", path.read_bytes())

    def test_acquisition_time_is_utc(self) -> None:
        _, rows = ff.parse_csv(CSV)
        self.assertEqual(ff.acquired_at(rows[0]), dt.datetime(2017, 8, 24, 10, 51, tzinfo=dt.UTC))
        self.assertEqual(ff.acquired_at(rows[1]), dt.datetime(2017, 8, 25, 0, 49, tzinfo=dt.UTC))


if __name__ == "__main__":
    unittest.main()
