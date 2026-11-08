# SPDX-License-Identifier: GPL-3.0-or-later
"""Writer for the engine's GeoTIFF subset (ADR-0012), shared by the landscape scripts.

Little-endian classic TIFF, one band, uncompressed, one strip, float32 or uint8, georeferenced
with ModelPixelScale, ModelTiepoint and a GeoKeyDirectory naming a projected EPSG code. The same
array and parameters always give the same bytes.
"""

from __future__ import annotations

import struct

import numpy as np


def geotiff_bytes(
    array: np.ndarray,
    cell_size_m: float,
    origin_easting_m: float,
    origin_northing_m: float,
    epsg: int,
) -> bytes:
    """Encode a 2-D float32 or uint8 array as the ADR-0012 GeoTIFF subset.

    Little-endian classic TIFF, one band, uncompressed, one strip, tags in ascending order,
    pixel data first, then the IFD, then out-of-line tag values. Same layout as the engine writer.
    The origin is the upper-left corner of the upper-left cell; `epsg` is a projected CRS code.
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
        (33922, double, [0.0, 0.0, 0.0, origin_easting_m, origin_northing_m, 0.0]),
        # GeoKeyDirectory: Projected model, PixelIsArea, ProjectedCSType = EPSG.
        (34735, short, [1, 1, 0, 3, 1024, 0, 1, 1, 1025, 0, 1, 1, 3072, 0, 1, epsg]),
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
