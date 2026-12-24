#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Download FIRMS archive fire detections around the Kresna fire of August 2017 (A2, ADR-0029).

  python scripts/data/fetch_firms.py --out data/raw/firms/kresna-2017

Sources (docs/data/sources.md, row D8): the FIRMS area API, archive ("standard processing") data of
VIIRS S-NPP 375 m (VIIRS_SNPP_SP) and MODIS Collection 6.1 (MODIS_SP). The API takes at most five
days per request, so the days are fetched in chunks. Every column FIRMS gives is kept (latitude,
longitude, scan, track, acq_date, acq_time, satellite, instrument, confidence, daynight, ...).
acq_date and acq_time are UTC.

The key. FIRMS needs a free MAP_KEY. The script reads it from the environment variable
FIRMS_MAP_KEY and never prints it, writes it to a file, or keeps it in a saved URL: saved URLs
carry the placeholder [MAP_KEY], and every error message is redacted.

Output (in --out, which should be under the git-ignored data/raw/):
  VIIRS_SNPP_SP.csv, MODIS_SP.csv  one file per source, rows sorted by UTC time, then position;
                                   only rows inside the box; the original header and column order
  fetch.json                       for each file: URL template (no key), retrieval date, rows, SHA-256

Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import os
import sys
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from pathlib import Path

API = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
KEY_ENV = "FIRMS_MAP_KEY"
KEY_PLACEHOLDER = "[MAP_KEY]"
SOURCES = ("VIIRS_SNPP_SP", "MODIS_SP")
MAX_DAYS_PER_REQUEST = 5  # the area API answers "Invalid day range. Expects [1..5]." above it
USER_AGENT = "python-data-script/1.0"
REQUIRED_COLUMNS = ("latitude", "longitude", "scan", "track", "acq_date", "acq_time", "satellite",
                    "instrument", "confidence", "daynight")
LICENCE = ("NASA FIRMS data are free and open without restriction (NASA Earth Science Data and "
           "Information Policy); credit requested: see docs/data/ATTRIBUTION.md")

# The box around the fire, west, south, east, north (degrees). It holds the Kresna landscape
# (23.055 to 23.245 E, 41.729 to 41.871 N) with about 10 to 15 km to spare, so that unrelated
# fires nearby are seen and can be told apart.
DEFAULT_BOX = (22.9, 41.6, 23.4, 42.0)
DEFAULT_START = dt.date(2017, 8, 23)
DEFAULT_END = dt.date(2017, 9, 1)

Box = tuple[float, float, float, float]
Opener = Callable[[str, float], bytes]


class FirmsError(Exception):
    """A download or parsing problem. Its message never holds the key."""


def read_key() -> str:
    key = os.environ.get(KEY_ENV, "").strip()
    if not key:
        raise FirmsError(f"set {KEY_ENV} to a FIRMS MAP_KEY (https://firms.modaps.eosdis.nasa.gov/api/map_key/)")
    return key


def redact(text: str, key: str) -> str:
    return text.replace(key, KEY_PLACEHOLDER) if key else text


def day_chunks(start: dt.date, end: dt.date, max_days: int) -> list[tuple[dt.date, int]]:
    """Split the days start..end (both included) into (first day, number of days) requests."""
    if end < start:
        raise FirmsError(f"end {end} is before start {start}")
    chunks = []
    day = start
    while day <= end:
        days = min(max_days, (end - day).days + 1)
        chunks.append((day, days))
        day += dt.timedelta(days=days)
    return chunks


def area_url(key: str, source: str, box: Box, days: int, first_day: dt.date) -> str:
    area = ",".join(f"{v:g}" for v in box)
    return f"{API}/{key}/{source}/{area}/{days}/{first_day.isoformat()}"


def _urlopen(url: str, timeout: float) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def fetch_chunk(key: str, source: str, box: Box, days: int, first_day: dt.date,
                opener: Opener = _urlopen) -> str:
    """One API request. Errors are re-raised without the key and without the original exception."""
    url = area_url(key, source, box, days, first_day)
    try:
        body = opener(url, 120.0)
    except urllib.error.HTTPError as e:
        # Not the body: an error page may repeat the URL, which holds the key.
        message = f"FIRMS answered HTTP {e.code} for {source} {first_day} (+{days} days)"
    except Exception as e:  # noqa: BLE001 - any failure is reported, redacted
        message = f"FIRMS request for {source} {first_day} (+{days} days) failed: {type(e).__name__}: {e}"
    else:
        return body.decode("utf-8")
    raise FirmsError(redact(message, key)) from None


def parse_csv(text: str) -> tuple[list[str], list[dict[str, str]]]:
    """Header and rows of a FIRMS CSV. Text that is not a FIRMS CSV (an error message) fails."""
    reader = csv.reader(io.StringIO(text))
    try:
        header = next(reader)
    except StopIteration:
        raise FirmsError("empty answer from FIRMS") from None
    missing = [c for c in REQUIRED_COLUMNS if c not in header]
    if missing:
        # The answer itself is not shown: an error page may repeat the URL, which holds the key.
        raise FirmsError(f"FIRMS answer is not a detection CSV (missing {missing}, {len(text)} characters)")
    rows = []
    for line in reader:
        if not line:
            continue
        if len(line) != len(header):
            raise FirmsError(f"row with {len(line)} fields, header has {len(header)}")
        rows.append(dict(zip(header, line)))
    return header, rows


def in_box(rows: Iterable[dict[str, str]], box: Box) -> list[dict[str, str]]:
    west, south, east, north = box
    return [r for r in rows if west <= float(r["longitude"]) <= east and south <= float(r["latitude"]) <= north]


def acquired_at(row: dict[str, str]) -> dt.datetime:
    """UTC time of a detection: acq_date plus acq_time (HHMM, leading zeros dropped by FIRMS)."""
    hhmm = int(row["acq_time"])
    day = dt.date.fromisoformat(row["acq_date"])
    return dt.datetime(day.year, day.month, day.day, hhmm // 100, hhmm % 100, tzinfo=dt.UTC)


def _order(row: dict[str, str]) -> tuple:
    return (acquired_at(row), row.get("satellite", ""), float(row["latitude"]), float(row["longitude"]))


def merge(chunks: Iterable[list[dict[str, str]]]) -> list[dict[str, str]]:
    """All rows of all chunks, without exact duplicates, sorted by UTC time, satellite and position."""
    seen = {}
    for rows in chunks:
        for row in rows:
            seen.setdefault(tuple(sorted(row.items())), row)
    return sorted(seen.values(), key=_order)


def write_csv(path: Path, header: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        for row in rows:
            writer.writerow([row[c] for c in header])


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(out: Path, box: Box, start: dt.date, end: dt.date, retrieved: str, opener: Opener = _urlopen) -> dict:
    key = read_key()
    summary = {"box": list(box), "start": start.isoformat(), "end": end.isoformat(), "files": {}}
    for source in SOURCES:
        header: list[str] | None = None
        parts = []
        urls = []
        for first_day, days in day_chunks(start, end, MAX_DAYS_PER_REQUEST):
            h, rows = parse_csv(fetch_chunk(key, source, box, days, first_day, opener))
            if header is None:
                header = h
            elif h != header:
                raise FirmsError(f"{source}: the columns changed between requests")
            parts.append(in_box(rows, box))
            urls.append(area_url(KEY_PLACEHOLDER, source, box, days, first_day))
        rows = merge(parts)
        path = out / f"{source}.csv"
        write_csv(path, header or [], rows)
        summary["files"][path.name] = {
            "source": source,
            "urls": urls,
            "retrieved": retrieved,
            "licence": LICENCE,
            "rows": len(rows),
            "sha256": sha256_file(path),
        }
    (out / "fetch.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True, help="output directory, under data/raw/")
    parser.add_argument("--box", type=float, nargs=4, default=DEFAULT_BOX, metavar=("W", "S", "E", "N"))
    parser.add_argument("--start", type=dt.date.fromisoformat, default=DEFAULT_START)
    parser.add_argument("--end", type=dt.date.fromisoformat, default=DEFAULT_END)
    parser.add_argument("--retrieved", default=dt.date.today().isoformat(), help="retrieval date recorded (YYYY-MM-DD)")
    args = parser.parse_args()
    try:
        summary = fetch(args.out, tuple(args.box), args.start, args.end, args.retrieved)
    except FirmsError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
