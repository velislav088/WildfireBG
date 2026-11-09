#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Reconstruct the observed perimeter of the August 2017 Kresna fire from Sentinel-2 dNBR (T-011a).

Method (docs/data/sources.md, row D5):
- Two Sentinel-2 L2A scenes of MGRS tile 34TFM from the AWS Open Data copy (Element 84 Earth
  Search, collection sentinel-2-l2a): before the fire, 22 August 2017, and after it, 1 September
  2017. The fire burned from 24 to 30 August 2017 (Gikov and Dimitrov, 2019). Both scenes are in
  EPSG:32634, the CRS of the Kresna tile, so no pixel reprojection is needed.
- A window around the Kresna tile (tile bounds plus 3 km) is read at 20 m: B08 (NIR, 10 m,
  averaged to 20 m), B12 (SWIR, 20 m) and SCL (scene classification, 20 m).
- NBR = (B08 - B12) / (B08 + B12); dNBR = NBR_pre - NBR_post.
- Pixels flagged in either scene as no data, saturated, cloud shadow, water, cloud or cirrus
  (SCL 0, 1, 3, 6, 8, 9, 10) are not counted as burned.
- Burned: dNBR >= 0.1 (Key and Benson; the threshold used by Gikov and Dimitrov, 2019). Clumps
  smaller than 1 ha (25 pixels, 8-connected) are removed, then connected components smaller than
  50 ha are dropped as noise unrelated to the fire.
- The result is polygonised and written as GeoJSON in WGS 84. Rasterise it onto the tile with
  rasterize_perimeter.py.

The windows are cached in data/cache/kresna_2017/ (ignored by git) and checked against the
SHA-256 pins below. Output goes to a path you choose; the default, data/raw/, is ignored by git.

Usage:
    python scripts/data/make_kresna_perimeter.py --out data/raw/kresna_2017_dnbr.geojson
    python scripts/data/rasterize_perimeter.py --perimeter data/raw/kresna_2017_dnbr.geojson \
        --landscape data/landscapes/kresna --out data/landscapes/kresna/observed_burned_2017.tif
Add --pin to print the SHA-256 of freshly downloaded windows instead of checking them.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
CACHE_DIR = REPO / "data" / "cache" / "kresna_2017"
CRS = "EPSG:32634"
PIXEL_M = 20.0
# Kresna tile bounds (data/landscapes/kresna/manifest.json) plus a 3 km margin.
BOUNDS = (670920.0 - 3000, 4622130.0 - 3000, 686280.0 + 3000, 4637490.0 + 3000)
COG = "https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/34/T/FM/2017/{month}/{item}/{band}.tif"
SCENES = {
    "pre": ("S2B_34TFM_20170822_0_L2A", 8),
    "post": ("S2B_34TFM_20170901_0_L2A", 9),
}
BANDS = ("B08", "B12", "SCL")
INVALID_SCL = (0, 1, 3, 6, 8, 9, 10)
THRESHOLD = 0.1
MIN_CLUMP_PX = 25  # 1 ha at 20 m
MIN_COMPONENT_PX = 1250  # 50 ha at 20 m
# SHA-256 of each cached window (int16/uint8 GeoTIFF written by this script), set with --pin.
PINS: dict[str, str] = {
    "S2B_34TFM_20170822_0_L2A_B08.tif": "5b486c50d67fa5b2e744c64b9ce929c5effb035afe2ac5610dd53546eba29cf5",
    "S2B_34TFM_20170822_0_L2A_B12.tif": "66faf45098e23229c21e29c169e4900f86f1557b3a0e60f3a2d953407f6d56eb",
    "S2B_34TFM_20170822_0_L2A_SCL.tif": "cbeb158d0358941c62523d7313ad468a35e5baf3e2ce885c4f91bbef60d982a3",
    "S2B_34TFM_20170901_0_L2A_B08.tif": "b172f5b4a7d66d3ca37b182cafb3c3ae795508da32a18b46c41dc8b0143cf0a1",
    "S2B_34TFM_20170901_0_L2A_B12.tif": "f0fa960b37b3df040a6f5a163a65c589585bea1cc8390c0b49041dde1d1fd37e",
    "S2B_34TFM_20170901_0_L2A_SCL.tif": "0015080620fba4dc3ac05fd34b15799ca9b7da1daa1f46d00ba7c526b22dddc8",
}


def nbr(nir: np.ndarray, swir: np.ndarray) -> np.ndarray:
    nir = nir.astype("float64")
    swir = swir.astype("float64")
    total = nir + swir
    out = np.zeros_like(total)
    np.divide(nir - swir, total, out=out, where=total > 0)
    return out


def burned_mask(
    pre: dict[str, np.ndarray],
    post: dict[str, np.ndarray],
    threshold: float = THRESHOLD,
    min_clump_px: int = MIN_CLUMP_PX,
    min_component_px: int = MIN_COMPONENT_PX,
) -> tuple[np.ndarray, np.ndarray]:
    """Return (burned 0/1 uint8 mask, dNBR) from pre and post dicts of B08, B12 and SCL arrays."""
    from rasterio.features import shapes, sieve, rasterize

    dnbr = nbr(pre["B08"], pre["B12"]) - nbr(post["B08"], post["B12"])
    invalid = np.isin(pre["SCL"], INVALID_SCL) | np.isin(post["SCL"], INVALID_SCL)
    invalid |= (pre["B08"] + pre["B12"] == 0) | (post["B08"] + post["B12"] == 0)
    mask = ((dnbr >= threshold) & ~invalid).astype("uint8")
    if min_clump_px > 1:
        # sieve also fills unburned holes below min_clump_px; masked pixels must stay unburned.
        mask = sieve(mask, size=min_clump_px, connectivity=8) & ~invalid
    # Drop whole 8-connected components below min_component_px (holes count as not burned).
    keep = []
    for geom, _ in shapes(mask, mask=mask == 1, connectivity=8):
        part = rasterize([(geom, 1)], out_shape=mask.shape, fill=0, dtype="uint8")
        if int((part & mask).sum()) >= min_component_px:
            keep.append(geom)
    if not keep:
        return np.zeros_like(mask), dnbr
    out = rasterize([(g, 1) for g in keep], out_shape=mask.shape, fill=0, dtype="uint8")
    return out & mask, dnbr


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch_window(scene: str, band: str, pin: bool) -> np.ndarray:
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_origin
    from rasterio.windows import from_bounds

    item, month = SCENES[scene]
    path = CACHE_DIR / f"{item}_{band}.tif"
    left, bottom, right, top = BOUNDS
    width, height = int((right - left) / PIXEL_M), int((top - bottom) / PIXEL_M)
    if not path.exists():
        url = COG.format(month=month, item=item, band=band)
        resampling = Resampling.average if band == "B08" else Resampling.nearest
        with rasterio.open(url) as src:
            if src.crs.to_string() != CRS:
                raise SystemExit(f"{url}: CRS {src.crs} is not {CRS}")
            data = src.read(
                1, window=from_bounds(left, bottom, right, top, src.transform),
                out_shape=(height, width), resampling=resampling,
            )
        dtype = "uint8" if band == "SCL" else "int16"
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        with rasterio.open(
            path, "w", driver="GTiff", dtype=dtype, count=1, height=height, width=width,
            crs=CRS, transform=from_origin(left, top, PIXEL_M, PIXEL_M),
        ) as dst:
            dst.write(data.astype(dtype), 1)
    digest = _sha256(path)
    if pin:
        print(f'    "{path.name}": "{digest}",', file=sys.stderr)
    elif PINS.get(path.name) != digest:
        raise SystemExit(f"{path}: SHA-256 {digest} does not match the pin; use --pin after checking")
    with rasterio.open(path) as src:
        return src.read(1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=REPO / "data" / "raw" / "kresna_2017_dnbr.geojson")
    parser.add_argument("--threshold", type=float, default=THRESHOLD)
    parser.add_argument("--pin", action="store_true", help="print window SHA-256 instead of checking")
    args = parser.parse_args(argv)

    from rasterio.features import shapes
    from rasterio.transform import from_origin
    from rasterio.warp import transform_geom

    arrays = {s: {b: fetch_window(s, b, args.pin) for b in BANDS} for s in SCENES}
    burned, _ = burned_mask(arrays["pre"], arrays["post"], threshold=args.threshold)
    left, _, _, top = BOUNDS
    transform = from_origin(left, top, PIXEL_M, PIXEL_M)
    features = [
        {"type": "Feature", "properties": {}, "geometry": transform_geom(CRS, "EPSG:4326", geom)}
        for geom, _ in shapes(burned, mask=burned == 1, connectivity=8, transform=transform)
    ]
    doc = {
        "type": "FeatureCollection",
        "name": "kresna_2017_dnbr",
        "description": (
            f"Sentinel-2 dNBR >= {args.threshold}, {SCENES['pre'][0]} minus {SCENES['post'][0]}; "
            "contains modified Copernicus Sentinel data 2017"
        ),
        "features": features,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(doc), encoding="utf-8")
    print(json.dumps({
        "status": "succeeded",
        "out": str(args.out),
        "threshold": args.threshold,
        "burned_pixels_20m": int(burned.sum()),
        "burned_area_ha": round(float(burned.sum()) * PIXEL_M * PIXEL_M / 10_000, 1),
        "components": len(features),
        "geojson_sha256": _sha256(args.out),
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
