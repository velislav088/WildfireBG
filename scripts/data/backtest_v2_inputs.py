#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Time zero, ignition and wind of the Kresna back-test v2, and its inputs manifest (A2, ADR-0029).

  python scripts/data/backtest_v2_inputs.py --retrieved YYYY-MM-DD

Reads what the other scripts downloaded (paths are the defaults below), fetches the ERA5 wind for
the ignition point with fetch_era5_wind.py, and writes the manifest
data/landscapes/kresna/backtest-v2-inputs.json. Nothing here runs the engine.

Rules (ADR-0029, items 18 to 20, and docs/model/backtest-v2-plan.md):
  - Coordinates. Detections and the scar are moved into the landscape's grid (UTM 34N, 30 m cells).
  - Footprint. Each detection stands for a rectangle centred on it, `scan` km wide (along the scan,
    taken as east-west) and `track` km high (along the track, taken as north-south), with its sides
    along the grid. The real pixel is turned by the orbit's inclination, about 10 to 15 degrees here;
    that is ignored. The footprint's cells are the cells whose centre is inside the rectangle (the
    rule of rasterize_perimeter.py); a footprint smaller than a cell takes the cell under its centre.
  - This fire. A detection belongs to the Kresna fire when its footprint is within BUFFER_M of the
    observed scar (the committed, simplified Sentinel-2 scar). Other detections in the box are other
    fires.
  - Time zero. The earliest VIIRS pass (S-NPP) with a detection of this fire. Time zero is the
    earliest acquisition minute of that pass's fire detections. Those detections are input only and
    are never scored.
  - Ignition cell. The engine takes one ignition cell. The primary cell is the burnable cell (in the
    pre-fire fuel layer) nearest the mean of the time-zero detection centres. For each time-zero
    detection, the burnable cell nearest its centre is listed too.
  - Run length: 48 hours at 6 s per step on the 30 m grid, 28,800 steps.

Needs numpy and rasterio (scripts/data/requirements.txt); the wind fetch needs the network.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import fetch_era5_wind
import fetch_firms
import fetch_overpasses
import numpy as np

SCRIPT_VERSION = "1.0.0"
REPO = Path(__file__).resolve().parents[2]
BUFFER_M = 1000.0  # docs/model/backtest-v2-plan.md, "Detections of this fire"
TIME_STEP_S = 6  # step_s_per_m 0.2 x 30 m (ADR-0029 item 1)
RUN_MIN = 48 * 60
MAX_STEPS = RUN_MIN * 60 // TIME_STEP_S
UTM_EPSG = 32634

DEFAULTS = {
    "firms": REPO / "data/raw/firms/kresna-2017",
    "overpasses": REPO / "data/cache/backtest-v2/overpasses.json",
    "prefire": REPO / "data/cache/backtest-v2/kresna-prefire-2016",
    "postfire": REPO / "data/landscapes/kresna",
    "scar": REPO / "docs/data/kresna-2017-observed-scar.geojson",
    "wind_raw": REPO / "data/raw/era5/kresna-2017.json",
    "wind_out": REPO / "data/cache/backtest-v2/wind_series.json",
    "out": REPO / "data/landscapes/kresna/backtest-v2-inputs.json",
}

Polygon = list[list[tuple[float, float]]]  # outer ring, then holes, in grid metres


class InputsError(Exception):
    pass


@dataclass(frozen=True)
class Grid:
    min_x: float
    max_y: float
    cell_size_m: float
    rows: int
    cols: int

    def cell_centre(self, row: int, col: int) -> tuple[float, float]:
        return (self.min_x + (col + 0.5) * self.cell_size_m, self.max_y - (row + 0.5) * self.cell_size_m)

    def cell_of(self, x: float, y: float) -> tuple[int, int] | None:
        col = math.floor((x - self.min_x) / self.cell_size_m)
        row = math.floor((self.max_y - y) / self.cell_size_m)
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return row, col
        return None


@dataclass(frozen=True)
class Rect:
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def width(self) -> float:
        return self.x1 - self.x0

    @property
    def height(self) -> float:
        return self.y1 - self.y0


@dataclass(frozen=True)
class Block:
    """Cells row0..row1 and col0..col1, both ends included."""

    row0: int
    row1: int
    col0: int
    col1: int

    @property
    def cells(self) -> int:
        return (self.row1 - self.row0 + 1) * (self.col1 - self.col0 + 1)


@dataclass
class Detection:
    row: dict[str, str]
    time: dt.datetime
    platform: str
    x: float
    y: float
    rect: Rect = field(init=False)

    def __post_init__(self) -> None:
        self.rect = footprint(self.x, self.y, float(self.row["scan"]), float(self.row["track"]))


@dataclass(frozen=True)
class TimeZero:
    time: dt.datetime
    detections: list[Detection]
    rejected_earlier: int  # VIIRS detections before time zero that are not this fire


# ---- Geometry ---------------------------------------------------------------------------------


def footprint(x: float, y: float, scan_km: float, track_km: float) -> Rect:
    half_x, half_y = scan_km * 500.0, track_km * 500.0
    return Rect(x - half_x, y - half_y, x + half_x, y + half_y)


def footprint_block(rect: Rect, grid: Grid) -> Block | None:
    """Cells whose centre is inside the rectangle, clipped to the grid; None when none is in it."""
    s = grid.cell_size_m
    col0 = math.ceil((rect.x0 - grid.min_x) / s - 0.5)
    col1 = math.floor((rect.x1 - grid.min_x) / s - 0.5)
    row0 = math.ceil((grid.max_y - rect.y1) / s - 0.5)
    row1 = math.floor((grid.max_y - rect.y0) / s - 0.5)
    if col0 > col1 or row0 > row1:  # smaller than a cell: the cell under its centre
        cell = grid.cell_of((rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2)
        return Block(cell[0], cell[0], cell[1], cell[1]) if cell else None
    row0, row1 = max(row0, 0), min(row1, grid.rows - 1)
    col0, col1 = max(col0, 0), min(col1, grid.cols - 1)
    if row0 > row1 or col0 > col1:
        return None
    return Block(row0, row1, col0, col1)


def is_hit(probability: np.ndarray, block: Block, threshold: float = 0.5) -> bool:
    """A detection is a hit when a cell of its footprint has burn probability >= threshold."""
    window = probability[block.row0:block.row1 + 1, block.col0:block.col1 + 1]
    return bool((window >= threshold).any())


def point_in_polygon(x: float, y: float, polygon: Polygon) -> bool:
    """Even-odd rule over the outer ring and its holes."""
    inside = False
    for ring in polygon:
        for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                inside = not inside
    return inside


def _point_rect_distance(x: float, y: float, r: Rect) -> float:
    return math.hypot(max(r.x0 - x, 0.0, x - r.x1), max(r.y0 - y, 0.0, y - r.y1))


def _point_segment_distance(px: float, py: float, a: tuple[float, float], b: tuple[float, float]) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    if dx == 0 and dy == 0:
        return math.hypot(px - a[0], py - a[1])
    t = max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)


def _segments_cross(a, b, c, d) -> bool:
    def orient(p, q, r) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    return (orient(a, b, c) > 0) != (orient(a, b, d) > 0) and (orient(c, d, a) > 0) != (orient(c, d, b) > 0)


def distance_to_scar(rect: Rect, scar: list[Polygon]) -> float:
    """0 when the rectangle overlaps the scar, else the shortest distance between them, in metres."""
    corners = [(rect.x0, rect.y0), (rect.x1, rect.y0), (rect.x1, rect.y1), (rect.x0, rect.y1)]
    sides = list(zip(corners, corners[1:] + corners[:1]))
    best = math.inf
    for polygon in scar:
        if any(point_in_polygon(cx, cy, polygon) for cx, cy in corners):
            return 0.0
        for ring in polygon:
            for a, b in zip(ring, ring[1:] + ring[:1]):
                if any(_segments_cross(a, b, c, d) for c, d in sides):
                    return 0.0
                best = min(best, _point_rect_distance(a[0], a[1], rect),
                           *(_point_segment_distance(cx, cy, a, b) for cx, cy in corners))
    return 0.0 if best == 0.0 else best


# ---- Selection --------------------------------------------------------------------------------


def group_detection_passes(detections: Iterable[Detection]) -> list[list[Detection]]:
    """Detections of one satellite less than 30 minutes apart are one pass."""
    passes: list[list[Detection]] = []
    for d in sorted(detections, key=lambda d: (d.platform, d.time)):
        last = passes[-1][-1] if passes else None
        if last is not None and last.platform == d.platform and d.time - last.time < fetch_overpasses.SAME_PASS:
            passes[-1].append(d)
        else:
            passes.append([d])
    return sorted(passes, key=lambda p: (p[0].time, p[0].platform))


def select_time_zero(detections: list[Detection], scar: list[Polygon], buffer_m: float = BUFFER_M) -> TimeZero:
    rejected = 0
    for group in group_detection_passes(d for d in detections if d.platform == "S-NPP"):
        fire = [d for d in group if distance_to_scar(d.rect, scar) <= buffer_m]
        if fire:
            return TimeZero(min(d.time for d in fire), sorted(fire, key=lambda d: (d.time, d.y, d.x)), rejected)
        rejected += len(group)
    raise InputsError("no VIIRS detection near the observed scar")


def nearest_burnable(fuel: np.ndarray, grid: Grid, x: float, y: float) -> tuple[int, int]:
    """Burnable cell (fuel > 0) whose centre is nearest (x, y); ties take the lowest row, then column."""
    rows, cols = np.nonzero(fuel > 0)
    if rows.size == 0:
        raise InputsError("the fuel layer has no burnable cell")
    cx = grid.min_x + (cols + 0.5) * grid.cell_size_m
    cy = grid.max_y - (rows + 0.5) * grid.cell_size_m
    d2 = (cx - x) ** 2 + (cy - y) ** 2
    best = np.flatnonzero(d2 == d2.min())
    i = min(best, key=lambda k: (rows[k], cols[k]))
    return int(rows[i]), int(cols[i])


def burnable_in(fuel: np.ndarray, block: Block) -> int:
    return int((fuel[block.row0:block.row1 + 1, block.col0:block.col1 + 1] > 0).sum())


def mean_centre(detections: list[Detection]) -> tuple[float, float]:
    return (sum(d.x for d in detections) / len(detections), sum(d.y for d in detections) / len(detections))


def minutes_after(t0: dt.datetime, t: dt.datetime) -> int:
    return int((t - t0).total_seconds() // 60)


def nearest_step(minutes: float) -> int:
    return round(minutes * 60 / TIME_STEP_S)


# ---- Reading the inputs (rasterio) -------------------------------------------------------------


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_grid(landscape: Path) -> Grid:
    m = json.loads((landscape / "manifest.json").read_text(encoding="utf-8"))
    min_x, _, _, max_y = m["bounds"]["utm"]
    return Grid(float(min_x), float(max_y), float(m["cell_size_m"]), int(m["rows"]), int(m["cols"]))


def read_fuel(landscape: Path) -> np.ndarray:
    import rasterio

    with rasterio.open(landscape / "fuel.tif") as src:
        return src.read(1)


def to_utm(lons: list[float], lats: list[float]) -> tuple[list[float], list[float]]:
    from rasterio.warp import transform

    return transform("EPSG:4326", f"EPSG:{UTM_EPSG}", lons, lats)


def to_lonlat(x: float, y: float) -> tuple[float, float]:
    from rasterio.warp import transform

    lons, lats = transform(f"EPSG:{UTM_EPSG}", "EPSG:4326", [x], [y])
    return lons[0], lats[0]


def load_scar(path: Path) -> list[Polygon]:
    from rasterize_perimeter import load_geometries

    polygons = []
    for geom in load_geometries(path):
        parts = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        for part in parts:
            rings = []
            for ring in part:
                xs, ys = to_utm([p[0] for p in ring], [p[1] for p in ring])
                rings.append(list(zip(xs, ys)))
            polygons.append(rings)
    return polygons


def load_detections(firms_dir: Path) -> list[Detection]:
    out = []
    for source in fetch_firms.SOURCES:
        _, rows = fetch_firms.parse_csv((firms_dir / f"{source}.csv").read_text(encoding="utf-8"))
        if not rows:
            continue
        xs, ys = to_utm([float(r["longitude"]) for r in rows], [float(r["latitude"]) for r in rows])
        for r, x, y in zip(rows, xs, ys, strict=True):
            out.append(Detection(r, fetch_firms.acquired_at(r), fetch_overpasses.platform_of(r), x, y))
    return out


# ---- The manifest -------------------------------------------------------------------------------


def _cell_record(grid: Grid, fuel: np.ndarray, row: int, col: int) -> dict:
    lon, lat = to_lonlat(*grid.cell_centre(row, col))
    return {"row": row, "col": col, "lat": round(lat, 6), "lon": round(lon, 6), "fuel": int(fuel[row, col])}


def _detection_record(d: Detection, grid: Grid, fuel: np.ndarray, scar: list[Polygon]) -> dict:
    block = footprint_block(d.rect, grid)
    row, col = nearest_burnable(fuel, grid, d.x, d.y)
    keep = ("latitude", "longitude", "scan", "track", "acq_date", "acq_time", "satellite", "instrument",
            "confidence", "frp", "daynight", "version")
    return {
        "firms": {k: d.row[k] for k in keep if k in d.row},
        "utc": d.time.strftime("%Y-%m-%dT%H:%MZ"),
        "footprint_utm_m": [round(v, 1) for v in (d.rect.x0, d.rect.y0, d.rect.x1, d.rect.y1)],
        "footprint_km": [float(d.row["scan"]), float(d.row["track"])],
        "footprint_cells": None if block is None else {
            "rows": [block.row0, block.row1], "cols": [block.col0, block.col1], "cells": block.cells,
            "burnable": burnable_in(fuel, block)},
        "distance_to_scar_m": round(distance_to_scar(d.rect, scar), 1),
        "centre_inside_scar": any(point_in_polygon(d.x, d.y, p) for p in scar),
        "nearest_burnable_cell": {"row": row, "col": col},
    }


def window_summary(detections: list[Detection], scar: list[Polygon], t0: dt.datetime) -> list[dict]:
    """Passes after time zero and inside the window that detected this fire: the scored overpasses."""
    end = t0 + dt.timedelta(minutes=RUN_MIN)
    out = []
    for group in group_detection_passes(d for d in detections if t0 < d.time <= end):
        fire = [d for d in group if distance_to_scar(d.rect, scar) <= BUFFER_M]
        if not fire:
            continue
        first = min(d.time for d in fire)
        out.append({"platform": group[0].platform, "utc": first.strftime("%Y-%m-%dT%H:%MZ"),
                    "minutes_after_t0": minutes_after(t0, first), "fire_detections": len(fire),
                    "other_detections": len(group) - len(fire)})
    return out


def other_fires(detections: list[Detection], scar: list[Polygon]) -> dict:
    far = [d for d in detections if distance_to_scar(d.rect, scar) > BUFFER_M]
    return {"detections": len(far),
            "nearest_distance_to_scar_m": round(min((distance_to_scar(d.rect, scar) for d in far), default=0.0), 1),
            "days": sorted({d.row["acq_date"] for d in far})}


def build(args: argparse.Namespace) -> dict:
    grid = load_grid(args.prefire)
    if load_grid(args.postfire) != grid:
        raise InputsError("the pre-fire and post-fire landscapes are not on the same grid")
    prefire_manifest = json.loads((args.prefire / "manifest.json").read_text(encoding="utf-8"))
    postfire_manifest = json.loads((args.postfire / "manifest.json").read_text(encoding="utf-8"))
    for name, landscape, manifest in (("pre-fire", args.prefire, prefire_manifest),
                                      ("post-fire", args.postfire, postfire_manifest)):
        for raster, digest in manifest["checksums"].items():
            if sha256_file(landscape / raster) != digest:
                raise InputsError(f"{name} {raster} does not match its manifest")
    if prefire_manifest["checksums"]["elevation.tif"] != postfire_manifest["checksums"]["elevation.tif"]:
        raise InputsError("the pre-fire landscape's elevation differs from the Kresna landscape's")
    fuel = read_fuel(args.prefire)
    scar = load_scar(args.scar)
    detections = load_detections(args.firms)

    tz = select_time_zero(detections, scar)
    cx, cy = mean_centre(tz.detections)
    row, col = nearest_burnable(fuel, grid, cx, cy)
    primary = _cell_record(grid, fuel, row, col)

    wind = fetch_era5_wind.fetch(primary["lat"], primary["lon"], tz.time, RUN_MIN, args.wind_raw, args.wind_out,
                                 args.retrieved)
    series = json.loads(args.wind_out.read_text(encoding="utf-8"))["wind_series"]

    import compare_fuel_epochs

    scar_mask = compare_fuel_epochs.scar_mask(args.scar, args.prefire / "fuel.tif")
    fuels = compare_fuel_epochs.compare(fuel, read_fuel(args.postfire), scar_mask, grid.cell_size_m ** 2 / 10_000)

    firms_fetch = json.loads((args.firms / "fetch.json").read_text(encoding="utf-8"))
    overpass_doc = json.loads(args.overpasses.read_text(encoding="utf-8"))
    passes = fetch_overpasses.group_passes(fetch_overpasses.load(args.overpasses))
    t0_lat, t0_lon = primary["lat"], primary["lon"]
    covering = [p for p in passes if fetch_overpasses.pass_covers(p, t0_lat, t0_lon)]
    before_t0 = [p for p in covering if fetch_overpasses.covering_time(p, t0_lat, t0_lon) < tz.time
                 and not (p.platform == "S-NPP" and abs(p.time - tz.time) < fetch_overpasses.SAME_PASS)]
    last_viirs = max((p for p in before_t0 if p.platform == "S-NPP"), key=lambda p: p.time, default=None)
    last_any = max(before_t0, key=lambda p: fetch_overpasses.covering_time(p, t0_lat, t0_lon), default=None)

    def pass_record(p):
        if p is None:
            return None
        t = fetch_overpasses.covering_time(p, t0_lat, t0_lon)
        return {"platform": p.platform, "utc": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "granules": [g.granule_id for g in p.granules],
                "minutes_before_t0": round((tz.time - t).total_seconds() / 60, 1)}

    pins = json.loads((REPO / "data/manifest.json").read_text(encoding="utf-8"))["sources"]
    lc2016 = pins["cgls-lc100-2016/kresna-window.npy"]
    sources = [
        {"id": "D8", "name": "NASA FIRMS archive detections, " + info["source"],
         "file": f"data/raw/firms/kresna-2017/{name}",
         "urls": info["urls"], "retrieved": info["retrieved"], "licence": info["licence"], "rows": info["rows"],
         "sha256": info["sha256"]}
        for name, info in firms_fetch["files"].items()
    ] + [
        {"id": "D9", "name": "NASA CMR granule metadata of VNP14IMG v002, MOD14 v061 and MYD14 v061",
         "file": "data/cache/backtest-v2/overpasses.json", "urls": list(overpass_doc["urls"].values()),
         "retrieved": overpass_doc["retrieved"], "licence": "NASA Earth science data use policy: open, no restriction",
         "granules": len(overpass_doc["granules"]), "sha256": sha256_file(args.overpasses)},
        {"id": "D4", "name": "Open-Meteo historical weather API, ERA5 (models=era5), hourly 10 m wind",
         "file": "data/raw/era5/kresna-2017.json", "url": wind["url"], "retrieved": wind["retrieved"],
         "licence": wind["licence"], "sha256": wind["raw_sha256"]},
        {"id": "D2", "name": lc2016["name"], "version": lc2016["version"], "url": lc2016["url"], "doi": lc2016["doi"],
         "retrieved": lc2016["retrieved"], "licence": lc2016["licence"],
         "file": "data/cache/cgls-lc100-2016/kresna-window.npy", "sha256": lc2016["sha256"]},
        {"id": "D5", "name": "Kresna 2017 observed scar (Sentinel-2 dNBR, simplified to 30 m)",
         "file": "docs/data/kresna-2017-observed-scar.geojson",
         "licence": "Contains modified Copernicus Sentinel data 2017",
         "sha256": sha256_file(args.scar)},
    ]
    return {
        "schema_version": 1,
        "name": "Kresna 2017 back-test v2: inputs",
        "spec": "docs/decisions/ADR-0029-real-time-and-wind-series.md, items 18 to 20; docs/model/backtest-v2-plan.md",
        "generator": {"script": "scripts/data/backtest_v2_inputs.py", "version": SCRIPT_VERSION},
        "sources": sources,
        "landscape": {
            "dir": "data/cache/backtest-v2/kresna-prefire-2016",
            "built_by": "python scripts/data/make_bulgaria_landscape.py --tile kresna --land-cover-epoch 2016 "
                        "--out data/cache/backtest-v2/kresna-prefire-2016",
            "manifest_sha256": sha256_file(args.prefire / "manifest.json"),
            "checksums": prefire_manifest["checksums"],
            "same_grid_and_elevation_as": "data/landscapes/kresna",
        },
        "fuel_comparison_2016_vs_2019": {
            part: {k: fuels[part][k] for k in ("cells", "before", "after", "difference", "changed_cells",
                                               "changed_fraction")}
            for part in ("all", "scar", "outside_scar")
        },
        "selection": {"buffer_m": BUFFER_M, "rule": "footprint within buffer_m of the observed scar",
                      "other_fires": other_fires(detections, scar)},
        "time_zero": {
            "utc": tz.time.strftime("%Y-%m-%dT%H:%MZ"),
            "platform": "S-NPP",
            "instrument": "VIIRS",
            "viirs_detections_before_not_this_fire": tz.rejected_earlier,
            "previous_viirs_pass_without_detection": pass_record(last_viirs),
            "previous_pass_any_satellite": pass_record(last_any),
        },
        "ignition": {
            "note": "Input only, never scored. A detection marks a satellite overpass, not the ignition time or point.",
            "detections": [_detection_record(d, grid, fuel, scar) for d in tz.detections],
            "mean_centre_utm_m": [round(cx, 1), round(cy, 1)],
            "primary_cell": primary,
        },
        "run": {"time_step_s": TIME_STEP_S, "run_min": RUN_MIN, "max_steps": MAX_STEPS,
                "model_version": "0.4-calibrated"},
        "wind": {
            "era5_cell": wind["era5_cell"],
            "requested_point": wind["requested_point"],
            "entries": wind["entries"],
            "outside_wind_domain_entries": wind["outside_wind_domain_entries"],
            "series_file": "data/cache/backtest-v2/wind_series.json",
            "series_sha256": wind["series_sha256"],
            "wind_series": series,
        },
        "scored_passes_in_window": window_summary(detections, scar, tz.time),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name, default in DEFAULTS.items():
        parser.add_argument("--" + name.replace("_", "-"), dest=name, type=Path, default=default)
    parser.add_argument("--retrieved", required=True, help="retrieval date of the wind (YYYY-MM-DD)")
    args = parser.parse_args()
    try:
        manifest = build(args)
    except (InputsError, fetch_era5_wind.WindError, fetch_firms.FirmsError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    args.out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    t = manifest["time_zero"]
    p = manifest["ignition"]["primary_cell"]
    print(f"time zero {t['utc']} ({len(manifest['ignition']['detections'])} VIIRS detections); ignition cell row "
          f"{p['row']}, col {p['col']} ({p['lat']}, {p['lon']}), fuel {p['fuel']}; "
          f"wind {manifest['wind']['entries']} entries from ERA5 cell {manifest['wind']['era5_cell']}")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
