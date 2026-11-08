#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate a deterministic synthetic landscape for engine tests and the first demo (T-004).

Output (in --out), matching docs/engine-interface.md "Landscape directory":
  elevation.tif  float32, metres, uncompressed single-strip GeoTIFF (ADR-0012 subset)
  fuel.tif       uint8 fuel class codes 0-4 (config/spread_model.yaml)
  manifest.json  schema_version, name, crs, cell_size_m, rows, cols, sources, checksums,
                 and a "generator" record (script, version, seed)

Elevation rule. A sum of six plane waves (sines). For each wave k, a seeded generator picks a
direction, a frequency of 1 to 4 cycles across the grid, a phase, and an amplitude 1/frequency.
The sum is rescaled linearly to 0-600 m and rounded to 0.1 m. Rounding keeps the bytes stable
when the last bits of sin() differ between platforms.

Fuel rule. A second sum of sines, `cover`, is rescaled to [-1, 1]. With h = elevation / 600:
  cover >  0.75             -> 0 non_burnable  (rock outcrops)
  h < 0.20                  -> 4 cropland_low  (valley floors)
  h > 0.80                  -> 1 grass         (open ridges)
  cover >  0.15             -> 3 forest
  cover > -0.35             -> 2 shrub
  otherwise                 -> 1 grass
The rules apply in this order. The first match wins.

Randomness. Parameters come from splitmix64, the same generator the engine uses
(sim/include/wildfire/model.hpp). They do not depend on numpy's random streams, which may
change between numpy versions.

Georeferencing. Placed arbitrarily in WGS 84 / UTM zone 35N (EPSG:32635). The upper-left corner
is at easting 300000 m, northing 4650000 m. The place is not real terrain.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
from pathlib import Path

import numpy as np

GENERATOR_VERSION = "1.0.0"
CELL_SIZE_M = 30.0
MAX_ELEVATION_M = 600.0
ORIGIN_EASTING_M = 300000.0
ORIGIN_NORTHING_M = 4650000.0
EPSG = 32635
WAVES = 6

_MASK = (1 << 64) - 1
_GAMMA = 0x9E3779B97F4A7C15


class SplitMix64:
    """splitmix64, identical to wildfire::SplitMix64 in the engine."""

    def __init__(self, seed: int) -> None:
        self.state = seed & _MASK

    def next(self) -> int:
        self.state = (self.state + _GAMMA) & _MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _MASK
        return z ^ (z >> 31)

    def uniform(self) -> float:
        """Uniform float on [0, 1) from the top 53 bits."""
        return (self.next() >> 11) / 9007199254740992.0


def sum_of_sines(rng: SplitMix64, size: int) -> np.ndarray:
    """Sum of WAVES plane waves on a size x size grid, rescaled to [0, 1]."""
    y, x = np.mgrid[0:size, 0:size].astype(np.float64) / size
    field = np.zeros((size, size), dtype=np.float64)
    for _ in range(WAVES):
        angle = 2.0 * math.pi * rng.uniform()
        frequency = 1.0 + 3.0 * rng.uniform()
        phase = 2.0 * math.pi * rng.uniform()
        along = x * math.cos(angle) + y * math.sin(angle)
        field += np.sin(2.0 * math.pi * frequency * along + phase) / frequency
    lo, hi = float(field.min()), float(field.max())
    return (field - lo) / (hi - lo)


def make_arrays(seed: int, size: int) -> tuple[np.ndarray, np.ndarray]:
    """Return (elevation float32 metres, fuel uint8) for a seed and grid size."""
    rng = SplitMix64(seed)
    h = sum_of_sines(rng, size)
    cover = 2.0 * sum_of_sines(rng, size) - 1.0
    elevation = (np.round(h * MAX_ELEVATION_M * 10.0) / 10.0).astype(np.float32)

    fuel = np.ones((size, size), dtype=np.uint8)  # default: grass
    fuel[cover > -0.35] = 2
    fuel[cover > 0.15] = 3
    fuel[h > 0.80] = 1
    fuel[h < 0.20] = 4
    fuel[cover > 0.75] = 0
    return elevation, fuel


def geotiff_bytes(array: np.ndarray, cell_size_m: float) -> bytes:
    """Encode a 2-D float32 or uint8 array as the ADR-0012 GeoTIFF subset.

    Little-endian classic TIFF, one band, uncompressed, one strip, tags in ascending order,
    pixel data first, then the IFD, then out-of-line tag values. Same layout as the engine writer.
    """
    rows, cols = array.shape
    is_float = array.dtype == np.float32
    if not is_float and array.dtype != np.uint8:
        raise ValueError("only float32 and uint8 are supported")
    data = array.astype("<f4" if is_float else "u1").tobytes()
    out = bytearray(b"II*\x00\x00\x00\x00\x00")
    data_offset = len(out)
    out += data
    if len(out) % 2:
        out += b"\x00"

    short, long_, double = 3, 4, 12
    tags = [
        (256, long_, [cols]),
        (257, long_, [rows]),
        (258, short, [32 if is_float else 8]),
        (259, short, [1]),  # no compression
        (262, short, [1]),  # BlackIsZero
        (273, long_, [data_offset]),
        (277, short, [1]),
        (278, long_, [rows]),
        (279, long_, [len(data)]),
        (284, short, [1]),
        (339, short, [3 if is_float else 1]),
        (33550, double, [cell_size_m, cell_size_m, 0.0]),
        (33922, double, [0.0, 0.0, 0.0, ORIGIN_EASTING_M, ORIGIN_NORTHING_M, 0.0]),
        # GeoKeyDirectory: Projected model, PixelIsArea, ProjectedCSType = EPSG.
        (34735, short, [1, 1, 0, 3, 1024, 0, 1, 1, 1025, 0, 1, 1, 3072, 0, 1, EPSG]),
    ]
    fmt = {short: "<H", long_: "<I", double: "<d"}

    ifd_offset = len(out)
    struct.pack_into("<I", out, 4, ifd_offset)
    extra_offset = ifd_offset + 2 + 12 * len(tags) + 4
    ifd = bytearray(struct.pack("<H", len(tags)))
    extra = bytearray()
    for tag, kind, values in tags:
        payload = b"".join(struct.pack(fmt[kind], v) for v in values)
        ifd += struct.pack("<HHI", tag, kind, len(values))
        if len(payload) <= 4:
            ifd += payload.ljust(4, b"\x00")
        else:
            ifd += struct.pack("<I", extra_offset + len(extra))
            extra += payload
            if len(extra) % 2:
                extra += b"\x00"
    ifd += b"\x00\x00\x00\x00"
    return bytes(out + ifd + extra)


def generate(seed: int, size: int, out: Path) -> dict:
    """Write the landscape into `out` and return its manifest."""
    if size < 8:
        raise ValueError("--size must be at least 8")
    if not 0 <= seed < 2**64:
        raise ValueError("--seed must be an unsigned 64-bit integer")
    elevation, fuel = make_arrays(seed, size)
    files = {
        "elevation.tif": geotiff_bytes(elevation, CELL_SIZE_M),
        "fuel.tif": geotiff_bytes(fuel, CELL_SIZE_M),
    }
    out.mkdir(parents=True, exist_ok=True)
    for name, blob in files.items():
        (out / name).write_bytes(blob)
    manifest = {
        "schema_version": 1,
        "name": out.name,
        "crs": f"EPSG:{EPSG}",
        "cell_size_m": CELL_SIZE_M,
        "rows": size,
        "cols": size,
        "sources": ["synthetic"],
        "checksums": {name: hashlib.sha256(blob).hexdigest() for name, blob in files.items()},
        "generator": {
            "script": "scripts/data/make_synthetic_landscape.py",
            "version": GENERATOR_VERSION,
            "seed": seed,
        },
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, required=True, help="unsigned 64-bit seed")
    parser.add_argument("--size", type=int, required=True, help="rows and columns (square grid)")
    parser.add_argument("--out", type=Path, required=True, help="output directory")
    args = parser.parse_args()
    manifest = generate(args.seed, args.size, args.out)
    print(json.dumps({"out": str(args.out), "checksums": manifest["checksums"]}))


if __name__ == "__main__":
    main()
