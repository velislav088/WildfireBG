#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Satellite overpasses over the Kresna fire, with or without a detection (A2, ADR-0029 item 20).

  python scripts/data/fetch_overpasses.py --out data/cache/backtest-v2/overpasses.json

The back-test reports, for every scored detection, the gap to the previous overpass whose swath
covered the same place (VIIRS or MODIS). FIRMS lists only overpasses that detected something, so
the overpasses are taken from NASA's Common Metadata Repository (CMR) instead: the granule metadata
of the active-fire products that FIRMS itself is made from, VNP14IMG (VIIRS S-NPP 375 m, 6-minute
granules), MOD14 (Terra) and MYD14 (Aqua, 5-minute granules). Every granule has a time span and a
footprint polygon, whether or not it held a fire pixel. No account or key is needed.

Method:
  - Granules are searched by a bounding box and a time window; the answer must fit in one page.
  - A granule covers a place when the place is inside its footprint polygon. CMR polygons have
    great-circle edges, so the test uses a gnomonic projection centred on the place, in which
    great circles are straight lines, and an ordinary point-in-polygon test.
  - Consecutive granules of one satellite (less than 30 minutes apart) are one pass. A pass's time is
    the middle of its granules' span; the error is at most 3 minutes for VIIRS and 2.5 for MODIS.
  - The previous pass for a detection at time t from satellite S is the latest pass that covers the
    detection's place, whose time is before t, and that is not S's own pass (same satellite, less
    than 30 minutes from t).

Limitation: the footprint polygon is a simplified outline of the swath. Near its edge a place can be
counted as covered when it was not, or the other way round.

Standard library only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import sys
import urllib.parse
import urllib.request
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

CMR = "https://cmr.earthdata.nasa.gov/search/granules.json"
USER_AGENT = "python-data-script/1.0"
PAGE_SIZE = 2000
SAME_PASS = dt.timedelta(minutes=30)

# Platform -> (CMR short name, version) of its active-fire product.
COLLECTIONS: dict[str, tuple[str, str]] = {
    "S-NPP": ("VNP14IMG", "002"),
    "Terra": ("MOD14", "061"),
    "Aqua": ("MYD14", "061"),
}
INSTRUMENT = {"S-NPP": "VIIRS", "Terra": "MODIS", "Aqua": "MODIS"}
DEFAULT_BOX = (22.9, 41.6, 23.4, 42.0)
DEFAULT_START = dt.datetime(2017, 8, 23, tzinfo=dt.UTC)
DEFAULT_END = dt.datetime(2017, 9, 2, tzinfo=dt.UTC)

Ring = list[tuple[float, float]]  # (latitude, longitude) pairs, closed


class OverpassError(Exception):
    pass


@dataclass(frozen=True)
class Granule:
    platform: str
    granule_id: str
    start: dt.datetime
    end: dt.datetime
    day_night: str
    polygons: list[Ring]


@dataclass(frozen=True)
class Pass:
    platform: str
    start: dt.datetime
    end: dt.datetime
    granules: tuple[Granule, ...]

    @property
    def time(self) -> dt.datetime:
        return self.start + (self.end - self.start) / 2


def _iso(t: dt.datetime) -> str:
    return t.astimezone(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_time(text: str) -> dt.datetime:
    return dt.datetime.fromisoformat(text).astimezone(dt.UTC)


def granules_url(short_name: str, version: str, box: tuple[float, float, float, float],
                 start: dt.datetime, end: dt.datetime) -> str:
    query = {
        "short_name": short_name,
        "version": version,
        "bounding_box": ",".join(f"{v:g}" for v in box),
        "temporal": f"{_iso(start)},{_iso(end)}",
        "page_size": str(PAGE_SIZE),
        "sort_key": "start_date",
    }
    return CMR + "?" + urllib.parse.urlencode(query)


def check_complete(entries: int, hits: int) -> None:
    if hits > entries:
        raise OverpassError(f"CMR has {hits} granules but returned {entries}; narrow the search")


def _ring(text: str) -> Ring:
    values = [float(v) for v in text.split()]
    if len(values) < 8 or len(values) % 2:
        raise OverpassError(f"bad CMR polygon: {text[:80]!r}")
    return [(values[i], values[i + 1]) for i in range(0, len(values), 2)]


def parse_granules(payload: dict, platform: str) -> list[Granule]:
    granules = []
    for entry in payload["feed"]["entry"]:
        rings = [_ring(polygon[0]) for polygon in entry.get("polygons", [])]
        if not rings:
            raise OverpassError(f"granule {entry.get('title')} has no footprint polygon")
        granules.append(Granule(platform, entry.get("producer_granule_id", entry["title"]),
                                _parse_time(entry["time_start"]), _parse_time(entry["time_end"]),
                                entry.get("day_night_flag", ""), rings))
    return granules


def granule_to_json(g: Granule) -> dict:
    return {"platform": g.platform, "granule": g.granule_id, "start": _iso(g.start), "end": _iso(g.end),
            "day_night": g.day_night, "polygons": [[list(p) for p in ring] for ring in g.polygons]}


def granule_from_json(d: dict) -> Granule:
    return Granule(d["platform"], d["granule"], _parse_time(d["start"]), _parse_time(d["end"]), d["day_night"],
                   [[(float(p[0]), float(p[1])) for p in ring] for ring in d["polygons"]])


def _unit(lat: float, lon: float) -> tuple[float, float, float]:
    la, lo = math.radians(lat), math.radians(lon)
    return (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))


def covers(ring: Ring, lat: float, lon: float) -> bool:
    """True when (lat, lon) is inside the ring, whose edges are great-circle arcs."""
    p = _unit(lat, lon)
    # Tangent-plane axes at p: east and north.
    east = (-math.sin(math.radians(lon)), math.cos(math.radians(lon)), 0.0)
    north = (p[1] * east[2] - p[2] * east[1], p[2] * east[0] - p[0] * east[2], p[0] * east[1] - p[1] * east[0])
    plane = []
    for vlat, vlon in ring:
        v = _unit(vlat, vlon)
        d = v[0] * p[0] + v[1] * p[1] + v[2] * p[2]
        if d <= 1e-9:  # a vertex 90 degrees or more away: these footprints are far smaller
            return False
        plane.append((sum(a * b for a, b in zip(v, east)) / d, sum(a * b for a, b in zip(v, north)) / d))
    inside = False
    for (x1, y1), (x2, y2) in zip(plane, plane[1:] + plane[:1]):
        if (y1 > 0) != (y2 > 0) and 0 < x1 + (0 - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def group_passes(granules: Iterable[Granule]) -> list[Pass]:
    """Join consecutive granules of one satellite into passes, sorted by time."""
    granules = list(granules)
    passes: list[Pass] = []
    for platform in sorted({g.platform for g in granules}):
        current: list[Granule] = []
        for g in sorted((g for g in granules if g.platform == platform), key=lambda g: g.start):
            if current and g.start - current[-1].end >= SAME_PASS:
                passes.append(Pass(platform, current[0].start, current[-1].end, tuple(current)))
                current = []
            current.append(g)
        if current:
            passes.append(Pass(platform, current[0].start, current[-1].end, tuple(current)))
    return sorted(passes, key=lambda p: (p.time, p.platform))


def pass_covers(p: Pass, lat: float, lon: float) -> bool:
    return any(covers(ring, lat, lon) for g in p.granules for ring in g.polygons)


def covering_time(p: Pass, lat: float, lon: float) -> dt.datetime:
    """Middle of the span of the pass's granules that cover the place."""
    hits = [g for g in p.granules if any(covers(ring, lat, lon) for ring in g.polygons)]
    start, end = min(g.start for g in hits), max(g.end for g in hits)
    return start + (end - start) / 2


def previous_pass(passes: list[Pass], lat: float, lon: float, t: dt.datetime, platform: str) -> Pass | None:
    best = None
    for p in passes:
        if p.platform == platform and abs(p.time - t) < SAME_PASS:
            continue
        if not pass_covers(p, lat, lon) or covering_time(p, lat, lon) >= t:
            continue
        if best is None or covering_time(p, lat, lon) > covering_time(best, lat, lon):
            best = p
    return best


def gap_minutes(p: Pass, t: dt.datetime, lat: float, lon: float) -> float:
    """Minutes from the pass over the place to t."""
    return (t - covering_time(p, lat, lon)).total_seconds() / 60.0


def platform_of(row: dict[str, str]) -> str:
    """FIRMS satellite code to platform: N is S-NPP; MODIS rows name Terra or Aqua."""
    code = {"N": "S-NPP", "Terra": "Terra", "Aqua": "Aqua", "T": "Terra", "A": "Aqua"}.get(row.get("satellite", ""))
    if code is None:
        raise OverpassError(f"unknown FIRMS satellite {row.get('satellite')!r}")
    return code


def fetch(out: Path, box: tuple[float, float, float, float], start: dt.datetime, end: dt.datetime,
          retrieved: str) -> dict:
    granules = []
    urls = {}
    for platform, (short_name, version) in COLLECTIONS.items():
        url = granules_url(short_name, version, box, start, end)
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=120) as response:
            hits = int(response.headers.get("CMR-Hits", "0"))
            payload = json.loads(response.read().decode("utf-8"))
        check_complete(len(payload["feed"]["entry"]), hits)
        granules += parse_granules(payload, platform)
        urls[platform] = url
    document = {"retrieved": retrieved, "urls": urls, "box": list(box), "start": _iso(start), "end": _iso(end),
                "granules": [granule_to_json(g) for g in sorted(granules, key=lambda g: (g.start, g.platform))]}
    out.parent.mkdir(parents=True, exist_ok=True)
    blob = (json.dumps(document, indent=1) + "\n").encode("utf-8")
    out.write_bytes(blob)
    return {"file": str(out), "granules": len(granules), "sha256": hashlib.sha256(blob).hexdigest()}


def load(path: Path) -> list[Granule]:
    return [granule_from_json(d) for d in json.loads(path.read_text(encoding="utf-8"))["granules"]]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True, help="output JSON, under data/cache/")
    parser.add_argument("--box", type=float, nargs=4, default=DEFAULT_BOX, metavar=("W", "S", "E", "N"))
    parser.add_argument("--retrieved", default=dt.date.today().isoformat())
    args = parser.parse_args()
    try:
        print(json.dumps(fetch(args.out, tuple(args.box), DEFAULT_START, DEFAULT_END, args.retrieved)))
    except (OverpassError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
