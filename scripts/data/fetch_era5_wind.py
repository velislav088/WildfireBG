#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""ERA5 hourly 10 m wind for the Kresna back-test v2, as an engine wind_series (A2, ADR-0029).

  python scripts/data/fetch_era5_wind.py --lat 41.81 --lon 23.18 --t0 2017-08-24T10:51Z \
      --raw data/raw/era5/kresna-2017.json --out data/cache/backtest-v2/wind_series.json

Source (docs/data/sources.md, row D4): the Open-Meteo historical weather API
(https://archive-api.open-meteo.com/v1/archive), CC BY 4.0, no key. The request names the ERA5
model explicitly (models=era5, the 0.25 degree reanalysis; not Open-Meteo's best-match blend), asks
for wind speed in m/s (wind_speed_unit=ms) and for UTC (timezone=GMT). Open-Meteo answers for the
ERA5 cell that holds the point; the answer's latitude and longitude are that cell, and the script
prints them.

Conversion, exactly as ADR-0029 item 19 says:
  - Open-Meteo gives the direction the wind blows FROM; the engine takes the direction it blows
    TOWARD: toward_deg = (from_deg + 180) mod 360.
  - Each hourly value becomes one entry. The hour that contains time zero is entry 0 (from_min 0).
    Each later hour starts at its offset in minutes from time zero. Entries stop before the end of
    the run (every from_min is less than the run's length in minutes, item 14). For a 48-hour run
    that is 48 entries when time zero is on the hour and 49 otherwise.
  - The value labelled hh:00 holds from hh:00 to the next hour.

Output:
  --raw  the Open-Meteo answer, without its generationtime_ms field (which changes on every call),
         with sorted keys, so its SHA-256 is reproducible
  --out  {"wind_series": [...]}, ready to paste into a request (request schema 2)

Standard library only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
USER_AGENT = "python-data-script/1.0"
LICENCE = "CC BY 4.0 (Open-Meteo); ERA5: Copernicus Climate Change Service, see docs/data/ATTRIBUTION.md"
RUN_MIN = 48 * 60  # the back-test window, ADR-0029 item 18


class WindError(Exception):
    pass


@dataclass(frozen=True)
class Hour:
    time: dt.datetime  # UTC, start of the hour
    speed_ms: float
    from_deg: float


def archive_url(lat: float, lon: float, start: dt.date, end: dt.date) -> str:
    query = {
        "latitude": f"{lat:g}",
        "longitude": f"{lon:g}",
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "hourly": "wind_speed_10m,wind_direction_10m",
        "wind_speed_unit": "ms",
        "timezone": "GMT",
        "models": "era5",
    }
    return ARCHIVE + "?" + urllib.parse.urlencode(query, safe=",")


def canonical_bytes(payload: dict) -> bytes:
    """The answer without its timing field, with sorted keys: the same data gives the same bytes."""
    kept = {k: v for k, v in payload.items() if k != "generationtime_ms"}
    return (json.dumps(kept, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def parse_hourly(payload: dict) -> list[Hour]:
    if payload.get("utc_offset_seconds") != 0:
        raise WindError(f"the answer is not in UTC (utc_offset_seconds={payload.get('utc_offset_seconds')})")
    units = payload.get("hourly_units", {})
    if units.get("wind_speed_10m") != "m/s" or units.get("wind_direction_10m") != "°":
        raise WindError(f"unexpected units {units}")
    hourly = payload["hourly"]
    out = []
    for text, speed, direction in zip(hourly["time"], hourly["wind_speed_10m"], hourly["wind_direction_10m"],
                                      strict=True):
        if speed is None or direction is None:
            raise WindError(f"no wind value at {text}")
        t = dt.datetime.fromisoformat(text).replace(tzinfo=dt.UTC)
        if out and t - out[-1].time != dt.timedelta(hours=1):
            raise WindError(f"hours are not consecutive at {text}")
        out.append(Hour(t, float(speed), float(direction)))
    return out


def toward_deg(from_deg: float) -> float:
    return float((from_deg + 180.0) % 360.0)


def wind_series(hours: list[Hour], t0: dt.datetime, run_min: int = RUN_MIN) -> list[dict]:
    """ADR-0029 item 19: entry 0 is the hour that contains t0; later hours start at their offset."""
    first = t0.replace(minute=0, second=0, microsecond=0)
    by_time = {h.time: h for h in hours}
    series = []
    k = 0
    while True:
        start = first + dt.timedelta(hours=k)
        from_min = 0 if k == 0 else int((start - t0).total_seconds() // 60)
        if from_min >= run_min:
            break
        hour = by_time.get(start)
        if hour is None:
            raise WindError(f"no ERA5 value for the hour starting {start.isoformat()}")
        series.append({"from_min": from_min, "speed_ms": hour.speed_ms, "toward_deg": toward_deg(hour.from_deg)})
        k += 1
    return series


def request_fragment(series: list[dict]) -> dict:
    return {"wind_series": series}


def outside_domain(series: list[dict], low: float, high: float) -> int:
    """Entries whose speed is outside the calibrated wind range (ADR-0029 item 4)."""
    return sum(1 for e in series if not low <= e["speed_ms"] <= high)


def fetch(lat: float, lon: float, t0: dt.datetime, run_min: int, raw: Path, out: Path, retrieved: str) -> dict:
    end = t0 + dt.timedelta(minutes=run_min)
    url = archive_url(lat, lon, t0.date(), end.date())
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        payload = json.loads(response.read().decode("utf-8"))
    raw_blob = canonical_bytes(payload)
    series = wind_series(parse_hourly(payload), t0, run_min)
    series_blob = (json.dumps(request_fragment(series), indent=2) + "\n").encode("utf-8")
    for path, blob in ((raw, raw_blob), (out, series_blob)):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blob)
    return {
        "url": url,
        "retrieved": retrieved,
        "licence": LICENCE,
        "requested_point": {"lat": lat, "lon": lon},
        "era5_cell": {"lat": payload["latitude"], "lon": payload["longitude"]},
        "t0_utc": t0.strftime("%Y-%m-%dT%H:%MZ"),
        "run_min": run_min,
        "entries": len(series),
        "outside_wind_domain_entries": outside_domain(series, 2.0, 12.0),
        "raw_sha256": hashlib.sha256(raw_blob).hexdigest(),
        "series_sha256": hashlib.sha256(series_blob).hexdigest(),
    }


def parse_utc(text: str) -> dt.datetime:
    t = dt.datetime.fromisoformat(text)
    if t.tzinfo is None or t.utcoffset() != dt.timedelta(0):
        raise argparse.ArgumentTypeError("give time zero in UTC, for example 2017-08-24T10:51Z")
    return t.astimezone(dt.UTC)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--lat", type=float, required=True, help="ignition point latitude")
    parser.add_argument("--lon", type=float, required=True, help="ignition point longitude")
    parser.add_argument("--t0", type=parse_utc, required=True, help="time zero in UTC, e.g. 2017-08-24T10:51Z")
    parser.add_argument("--run-min", type=int, default=RUN_MIN)
    parser.add_argument("--raw", type=Path, required=True, help="raw answer, under data/raw/")
    parser.add_argument("--out", type=Path, required=True, help="wind_series JSON, under data/cache/")
    parser.add_argument("--retrieved", default=dt.date.today().isoformat())
    args = parser.parse_args()
    try:
        summary = fetch(args.lat, args.lon, args.t0, args.run_min, args.raw, args.out, args.retrieved)
    except (WindError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
