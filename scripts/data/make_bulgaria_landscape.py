#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a real Bulgarian landscape in the engine's landscape format (T-008).

  python scripts/data/make_bulgaria_landscape.py --tile kresna --out data/landscapes/kresna

Output (in --out), matching docs/engine-interface.md "Landscape directory":
  elevation.tif  float32 metres, ADR-0012 GeoTIFF subset (uncompressed strips)
  fuel.tif       uint8 fuel class codes 0-4 (config/spread_model.yaml)
  manifest.json  tile id, name, CRS, grid, cell size, bounds, sources, checksums

Sources (docs/data/sources.md):
  D1  Copernicus DEM GLO-30, public AWS S3 bucket. The whole 1-degree tile is downloaded.
  D2  Copernicus Global Land Service Land Cover 100 m, collection 3, epoch 2019 (v3.0.1), discrete
      classification map, Zenodo record 3939050 (CC BY 4.0). The global file is 1.7 GB, so only a
      window around the tile is read over HTTP range requests (GDAL /vsicurl/). The window is cached
      as a .npy array. --land-cover-epoch 2016 reads the 2016 epoch of the same product instead
      (Zenodo record 3518026), the pre-fire land cover of the Kresna back-test v2 (ADR-0029, item 19).

Caching and pinning. Source files are cached under data/cache/ (ignored by git). Their SHA-256 values
are pinned in data/manifest.json. On every run each cached or downloaded source is checked against
its pin, and a mismatch stops the script: a changed source fails loudly. A source without a pin is
an error unless --pin is given, which records the pin after you have checked the source by hand.
For D2 the pin covers the extracted window (the pixels used), not the whole 1.7 GB file. Zenodo's
published MD5 of the full file is recorded for provenance.

Resampling. The output grid is a square of `size` cells of `cell_size_m` metres in the tile's UTM
zone, centred on the tile's centre point and snapped to multiples of the cell size.
  - Elevation: bilinear resampling from the 1 arc-second DEM.
  - Land cover: nearest neighbour from the 100 m map, so the fuel map has an effective resolution of
    about 100 m, not 30 m.
Both use GDAL through rasterio with one thread, so a re-run gives byte-identical files on the same
platform.

Fuel classes. Land-cover classes map to fuel classes with LAND_COVER_TO_FUEL below. This mapping is
an ASSUMPTION (no verified fuel map for Bulgaria exists; see docs/data/sources.md). A land-cover value
missing from the table stops the script instead of being guessed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import numpy as np

import geotiff_subset

SCRIPT_VERSION = "1.0.0"
REPO = Path(__file__).resolve().parents[2]
PINS_PATH = REPO / "data" / "manifest.json"
CACHE_DIR = REPO / "data" / "cache"
USER_AGENT = "WildfireBG-data-script/1.0 (+https://github.com/velislav088/WildfireBG)"

# Copernicus Global Land Cover class -> fuel class (config/spread_model.yaml). ASSUMPTION.
#   20 shrubs -> 2 shrub; 30 herbaceous vegetation -> 1 grass; 40 cropland -> 4 cropland_low;
#   111-116 closed forest and 121-126 open forest -> 3 forest;
#   50 urban, 60 bare/sparse, 70 snow and ice, 80 permanent water, 90 herbaceous wetland,
#   100 moss and lichen, 200 open sea -> 0 non_burnable.
LAND_COVER_TO_FUEL: dict[int, int] = {
    20: 2,
    30: 1,
    40: 4,
    **{c: 3 for c in (111, 112, 113, 114, 115, 116, 121, 122, 123, 124, 125, 126)},
    50: 0,
    60: 0,
    70: 0,
    80: 0,
    90: 0,
    100: 0,
    200: 0,
}

DEM_URL = (
    "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{tile}_DEM/"
    "Copernicus_DSM_COG_10_{tile}_DEM.tif"
)
LC_URL = (
    "https://zenodo.org/records/3939050/files/"
    "PROBAV_LC100_global_v3.0.1_2019-nrt_Discrete-Classification-map_EPSG-4326.tif"
)
LC_FULL_FILE_MD5 = "6898fbe3fb46a1110cd65e3a81ed7624"  # published by Zenodo for the global file
LC_WINDOW_MARGIN_DEG = 0.02  # extra land cover read around the tile, about 2 km


@dataclass(frozen=True)
class LandCoverEpoch:
    """One epoch of the Copernicus Global Land Service Land Cover 100 m, collection 3."""

    name: str
    version: str
    url: str
    doi: str
    full_file_md5: str  # published by Zenodo for the global file
    licence: str = "CC BY 4.0"


# The 2019 epoch builds the landscapes. The 2016 epoch is the pre-fire land cover of the Kresna
# back-test v2 (ADR-0029, item 19): same product, class table, grid and licence.
LAND_COVER_EPOCHS: dict[int, LandCoverEpoch] = {
    2019: LandCoverEpoch(
        name="Copernicus Global Land Service Land Cover 100 m, collection 3, epoch 2019, discrete classification",
        version="v3.0.1 (2019-nrt)",
        url=LC_URL,
        doi="10.5281/zenodo.3939050",
        full_file_md5=LC_FULL_FILE_MD5,
    ),
    2016: LandCoverEpoch(
        name="Copernicus Global Land Service Land Cover 100 m, collection 3, epoch 2016, discrete classification",
        version="v3.0.1 (2016-conso)",
        url="https://zenodo.org/records/3518026/files/"
        "PROBAV_LC100_global_v3.0.1_2016-conso_Discrete-Classification-map_EPSG-4326.tif",
        doi="10.5281/zenodo.3518026",
        full_file_md5="4cbbcec4b6d23af2d7358a47115a06d6",
    ),
}
DEFAULT_LAND_COVER_EPOCH = 2019


def land_cover_cache_key(tile_id: str, epoch: int) -> str:
    """Cache path (under data/cache/) and pin key of a tile's land-cover window."""
    return f"cgls-lc100-{epoch}/{tile_id}-window.npy"


class PipelineError(Exception):
    """A problem that must stop the build (bad source, missing pin, unmapped class)."""


@dataclass(frozen=True)
class Tile:
    tile_id: str
    name: str
    lat: float  # centre, degrees north
    lon: float  # centre, degrees east
    epsg: int  # UTM zone of the centre
    size: int  # cells per side
    cell_size_m: float


# Kresna Gorge, Struma valley, south-west Bulgaria: area of the August 2017 fire (T-011).
# Centre chosen on the gorge between Kresna and Stara Kresna. 23.15 E lies in UTM zone 34N.
TILES = {"kresna": Tile("kresna", "Kresna Gorge", 41.80, 23.15, 32634, 512, 30.0)}


@dataclass(frozen=True)
class Window:
    min_x: float
    min_y: float
    max_x: float
    max_y: float


@dataclass(frozen=True)
class Bounds:
    utm: Window
    lonlat: tuple[float, float, float, float]  # lon_min, lat_min, lon_max, lat_max


# ---- Pure helpers (tested without network or rasterio) ----------------------------------------


def map_land_cover(land_cover: np.ndarray) -> np.ndarray:
    """Map land-cover codes to fuel codes. Raises PipelineError on a code not in the table."""
    unknown = sorted(set(np.unique(land_cover).tolist()) - set(LAND_COVER_TO_FUEL))
    if unknown:
        raise PipelineError(f"land cover contains classes with no fuel mapping: {unknown}")
    lookup = np.zeros(256, dtype=np.uint8)
    for code, fuel in LAND_COVER_TO_FUEL.items():
        lookup[code] = fuel
    return lookup[land_cover]


def utm_window(center_x: float, center_y: float, size: int, cell_size_m: float) -> Window:
    """Square grid of `size` cells around a UTM point, corners snapped to the cell size."""
    half = size * cell_size_m / 2.0
    min_x = math.floor((center_x - half) / cell_size_m) * cell_size_m
    max_y = math.ceil((center_y + half) / cell_size_m) * cell_size_m
    return Window(min_x, max_y - size * cell_size_m, min_x + size * cell_size_m, max_y)


def dem_tiles(lon_min: float, lat_min: float, lon_max: float, lat_max: float) -> list[str]:
    """Copernicus DEM 1-degree tile ids (e.g. N41_00_E023_00) covering a box (north/east only)."""
    tiles = []
    for lat in range(math.floor(lat_min), math.floor(lat_max) + 1):
        for lon in range(math.floor(lon_min), math.floor(lon_max) + 1):
            tiles.append(f"N{lat:02d}_00_E{lon:03d}_00")
    return sorted(tiles)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_pin(path: Path, expected_sha256: str) -> None:
    actual = sha256_file(path)
    if actual != expected_sha256:
        raise PipelineError(
            f"SHA-256 of {path} is {actual}, but data/manifest.json pins {expected_sha256}. "
            "The source changed. Check it by hand before updating the pin."
        )


def require_pin(pins: dict, key: str) -> dict:
    entry = pins.get("sources", {}).get(key)
    if not entry or "sha256" not in entry:
        raise PipelineError(f"no pinned SHA-256 for {key} in data/manifest.json (check the source, then run with --pin)")
    return entry


def write_rasters(out: Path, elevation: np.ndarray, fuel: np.ndarray, window: Window, cell_size_m: float,
                  epsg: int) -> dict[str, str]:
    """Write elevation.tif and fuel.tif in the ADR-0012 subset. Returns their SHA-256 values."""
    out.mkdir(parents=True, exist_ok=True)
    blobs = {
        "elevation.tif": geotiff_subset.geotiff_bytes(elevation.astype(np.float32), cell_size_m, window.min_x,
                                                      window.max_y, epsg),
        "fuel.tif": geotiff_subset.geotiff_bytes(fuel.astype(np.uint8), cell_size_m, window.min_x, window.max_y, epsg),
    }
    for name, blob in blobs.items():
        (out / name).write_bytes(blob)
    return {name: hashlib.sha256(blob).hexdigest() for name, blob in blobs.items()}


def build_manifest(tile: Tile, bounds: Bounds, checksums: dict[str, str], sources: list[dict]) -> dict:
    return {
        "schema_version": 1,
        "tile": tile.tile_id,
        "name": tile.name,
        "crs": f"EPSG:{tile.epsg}",
        "cell_size_m": tile.cell_size_m,
        "rows": tile.size,
        "cols": tile.size,
        "centre": {"lat": tile.lat, "lon": tile.lon},
        "bounds": {
            "utm": [bounds.utm.min_x, bounds.utm.min_y, bounds.utm.max_x, bounds.utm.max_y],
            "lonlat": [round(v, 6) for v in bounds.lonlat],
        },
        "sources": sources,
        "fuel_mapping": {
            "status": "assumption",
            "table": {str(k): v for k, v in sorted(LAND_COVER_TO_FUEL.items())},
        },
        "resampling": {"elevation": "bilinear", "fuel": "nearest (effective resolution about 100 m)"},
        "checksums": checksums,
        "generator": {"script": "scripts/data/make_bulgaria_landscape.py", "version": SCRIPT_VERSION},
    }


# ---- Steps that need rasterio and, on the first run, the network -------------------------------


def tile_bounds(tile: Tile) -> Bounds:
    from rasterio.warp import transform

    xs, ys = transform("EPSG:4326", f"EPSG:{tile.epsg}", [tile.lon], [tile.lat])
    w = utm_window(xs[0], ys[0], tile.size, tile.cell_size_m)
    corner_x = [w.min_x, w.max_x, w.max_x, w.min_x]
    corner_y = [w.min_y, w.min_y, w.max_y, w.max_y]
    lons, lats = transform(f"EPSG:{tile.epsg}", "EPSG:4326", corner_x, corner_y)
    return Bounds(w, (min(lons), min(lats), max(lons), max(lats)))


def load_pins() -> dict:
    if PINS_PATH.exists():
        return json.loads(PINS_PATH.read_text(encoding="utf-8"))
    return {"schema_version": 1, "sources": {}}


def save_pins(pins: dict) -> None:
    PINS_PATH.parent.mkdir(parents=True, exist_ok=True)
    PINS_PATH.write_text(json.dumps(pins, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def fetch_dem_tile(tile_id: str, pins: dict, pin: bool, retrieved: str) -> tuple[Path, dict]:
    key = f"copernicus-dem-glo30/Copernicus_DSM_COG_10_{tile_id}_DEM.tif"
    path = CACHE_DIR / key
    url = DEM_URL.format(tile=tile_id)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        print(f"downloading {url}", file=sys.stderr)
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        tmp = path.with_suffix(".part")
        with urllib.request.urlopen(request, timeout=120) as response, tmp.open("wb") as f:
            for chunk in iter(lambda: response.read(1 << 20), b""):
                f.write(chunk)
        tmp.replace(path)
    if pin and key not in pins["sources"]:
        pins["sources"][key] = {
            "dataset": "D1",
            "name": "Copernicus DEM GLO-30",
            "version": "GLO-30 public release (AWS Open Data copy)",
            "url": url,
            "retrieved": retrieved,
            "sha256": sha256_file(path),
        }
    entry = require_pin(pins, key)
    verify_pin(path, entry["sha256"])
    return path, entry


def fetch_land_cover_window(tile: Tile, bounds: Bounds, pins: dict, pin: bool, retrieved: str,
                            epoch: int = DEFAULT_LAND_COVER_EPOCH) -> tuple[np.ndarray, list[float], dict]:
    """Land cover around the tile, as (array, geotransform, pin entry)."""
    lc = LAND_COVER_EPOCHS[epoch]
    key = land_cover_cache_key(tile.tile_id, epoch)
    path = CACHE_DIR / key
    if not path.exists():
        import rasterio
        from rasterio.windows import Window as RWindow

        lon_min, lat_min, lon_max, lat_max = bounds.lonlat
        print(f"reading a window of {lc.url}", file=sys.stderr)
        with rasterio.open("/vsicurl/" + lc.url) as src:
            res_x, _, origin_lon, _, res_y, origin_lat = tuple(src.transform)[:6]
            col0 = math.floor((lon_min - LC_WINDOW_MARGIN_DEG - origin_lon) / res_x)
            col1 = math.ceil((lon_max + LC_WINDOW_MARGIN_DEG - origin_lon) / res_x)
            row0 = math.floor((lat_max + LC_WINDOW_MARGIN_DEG - origin_lat) / res_y)
            row1 = math.ceil((lat_min - LC_WINDOW_MARGIN_DEG - origin_lat) / res_y)
            data = src.read(1, window=RWindow(col0, row0, col1 - col0, row1 - row0))
            geotransform = [origin_lon + col0 * res_x, res_x, 0.0, origin_lat + row0 * res_y, 0.0, res_y]
        path.parent.mkdir(parents=True, exist_ok=True)
        np.save(path, data, allow_pickle=False)
        path.with_suffix(".json").write_text(json.dumps({"geotransform": geotransform}) + "\n", encoding="utf-8")
    if pin and key not in pins["sources"]:
        pins["sources"][key] = {
            "dataset": "D2",
            "name": lc.name,
            "version": lc.version,
            "url": lc.url,
            "doi": lc.doi,
            "licence": lc.licence,
            "full_file_md5": lc.full_file_md5,
            "note": "Window extract read by HTTP range requests; the SHA-256 covers the extracted .npy only.",
            "retrieved": retrieved,
            "geotransform": json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))["geotransform"],
            "sha256": sha256_file(path),
        }
    entry = require_pin(pins, key)
    verify_pin(path, entry["sha256"])
    return np.load(path, allow_pickle=False), entry["geotransform"], entry


def build(tile: Tile, out: Path, pin: bool, retrieved: str, epoch: int = DEFAULT_LAND_COVER_EPOCH) -> dict:
    import rasterio
    from affine import Affine
    from rasterio.warp import Resampling, reproject

    bounds = tile_bounds(tile)
    pins = load_pins()
    tiles = dem_tiles(*bounds.lonlat)
    if len(tiles) != 1:
        raise PipelineError(f"the tile spans DEM tiles {tiles}; only single-tile windows are supported")
    dem_path, dem_entry = fetch_dem_tile(tiles[0], pins, pin, retrieved)
    land_cover, lc_geotransform, lc_entry = fetch_land_cover_window(tile, bounds, pins, pin, retrieved, epoch)
    if pin:
        save_pins(pins)

    dst_crs = f"EPSG:{tile.epsg}"
    dst_transform = Affine(tile.cell_size_m, 0.0, bounds.utm.min_x, 0.0, -tile.cell_size_m, bounds.utm.max_y)
    shape = (tile.size, tile.size)

    elevation = np.zeros(shape, dtype=np.float32)
    with rasterio.open(dem_path) as src:
        reproject(source=rasterio.band(src, 1), destination=elevation, dst_transform=dst_transform,
                  dst_crs=dst_crs, resampling=Resampling.bilinear, num_threads=1)

    land_cover_utm = np.full(shape, 255, dtype=np.uint8)
    reproject(source=land_cover, destination=land_cover_utm, src_transform=Affine.from_gdal(*lc_geotransform),
              src_crs="EPSG:4326", src_nodata=255, dst_transform=dst_transform, dst_crs=dst_crs, dst_nodata=255,
              resampling=Resampling.nearest, num_threads=1)
    fuel = map_land_cover(land_cover_utm)

    if not np.isfinite(elevation).all():
        raise PipelineError("elevation contains non-finite values after resampling")
    checksums = write_rasters(out, elevation, fuel, bounds.utm, tile.cell_size_m, tile.epsg)
    sources = [
        {k: dem_entry[k] for k in ("name", "version", "url", "retrieved", "sha256")},
        {k: lc_entry[k] for k in ("name", "version", "url", "doi", "licence", "retrieved", "sha256")},
    ]
    manifest = build_manifest(tile, bounds, checksums, sources)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    return {"manifest": manifest, "elevation": elevation, "fuel": fuel}


def summary(result: dict) -> str:
    m, elevation, fuel = result["manifest"], result["elevation"], result["fuel"]
    lon_min, lat_min, lon_max, lat_max = m["bounds"]["lonlat"]
    names = {0: "non_burnable", 1: "grass", 2: "shrub", 3: "forest", 4: "cropland_low"}
    lines = [
        f"tile {m['tile']} ({m['name']}), {m['rows']} x {m['cols']} cells of {m['cell_size_m']:g} m, {m['crs']}",
        f"bounds lon/lat: {lon_min:.5f} {lat_min:.5f} to {lon_max:.5f} {lat_max:.5f}",
        "bounds UTM:     {:.0f} {:.0f} to {:.0f} {:.0f}".format(*m["bounds"]["utm"]),
        f"elevation:      {float(elevation.min()):.1f} to {float(elevation.max()):.1f} m",
        "fuel classes:",
    ]
    total = fuel.size
    for code in range(5):
        lines.append(f"  {code} {names[code]:<13} {100.0 * float((fuel == code).sum()) / total:6.2f} %")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tile", choices=sorted(TILES), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--land-cover-epoch", type=int, choices=sorted(LAND_COVER_EPOCHS),
                        default=DEFAULT_LAND_COVER_EPOCH,
                        help="land-cover epoch (default 2019; 2016 is the pre-fire layer of the Kresna back-test v2)")
    parser.add_argument("--pin", action="store_true",
                        help="record SHA-256 pins for sources that have none (only after checking them)")
    parser.add_argument("--retrieved", default=None,
                        help="retrieval date (YYYY-MM-DD) recorded with new pins; required with --pin")
    args = parser.parse_args()
    if args.pin and not args.retrieved:
        parser.error("--pin needs --retrieved YYYY-MM-DD")
    try:
        result = build(TILES[args.tile], args.out, args.pin, args.retrieved or "", args.land_cover_epoch)
    except PipelineError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(summary(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
