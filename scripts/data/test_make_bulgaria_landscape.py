#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for make_bulgaria_landscape.py (T-008). No network access.

Run: python scripts/data/test_make_bulgaria_landscape.py
Exit code 77 means numpy is missing (CTest SKIP_RETURN_CODE). Tests that need rasterio skip
themselves when it is not installed.
"""

from __future__ import annotations

import hashlib
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import numpy as np
except ImportError:
    print("numpy not installed; skipping")
    sys.exit(77)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_bulgaria_landscape as bg  # noqa: E402

try:
    import rasterio  # noqa: F401

    HAVE_RASTERIO = True
except ImportError:
    HAVE_RASTERIO = False


def read_tags(blob: bytes) -> dict[int, tuple[int, int, int]]:
    ifd = struct.unpack_from("<I", blob, 4)[0]
    count = struct.unpack_from("<H", blob, ifd)[0]
    tags = {}
    for i in range(count):
        tag, kind, n, value = struct.unpack_from("<HHII", blob, ifd + 2 + 12 * i)
        tags[tag] = (kind, n, value)
    return tags


class ClassMappingTest(unittest.TestCase):
    def test_table_matches_the_brief(self) -> None:
        expected = {20: 2, 30: 1, 40: 4, 50: 0, 60: 0, 70: 0, 80: 0, 90: 0, 100: 0, 200: 0}
        expected.update({c: 3 for c in (111, 112, 113, 114, 115, 116, 121, 122, 123, 124, 125, 126)})
        self.assertEqual(bg.LAND_COVER_TO_FUEL, expected)

    def test_maps_an_array(self) -> None:
        lc = np.array([[20, 30, 40], [111, 126, 80]], dtype=np.uint8)
        np.testing.assert_array_equal(bg.map_land_cover(lc), np.array([[2, 1, 4], [3, 3, 0]], dtype=np.uint8))

    def test_unmapped_class_fails_loudly(self) -> None:
        with self.assertRaises(bg.PipelineError) as ctx:
            bg.map_land_cover(np.array([[20, 255]], dtype=np.uint8))
        self.assertIn("255", str(ctx.exception))

    def test_fuel_codes_exist_in_the_config(self) -> None:
        self.assertTrue(set(bg.LAND_COVER_TO_FUEL.values()) <= {0, 1, 2, 3, 4})


class LandCoverEpochTest(unittest.TestCase):
    def test_2019_is_the_default_and_unchanged(self) -> None:
        self.assertEqual(bg.DEFAULT_LAND_COVER_EPOCH, 2019)
        e = bg.LAND_COVER_EPOCHS[2019]
        self.assertEqual(e.url, bg.LC_URL)
        self.assertEqual(e.full_file_md5, bg.LC_FULL_FILE_MD5)
        self.assertEqual(e.doi, "10.5281/zenodo.3939050")
        self.assertEqual(e.version, "v3.0.1 (2019-nrt)")
        self.assertEqual(bg.land_cover_cache_key("kresna", 2019), "cgls-lc100-2019/kresna-window.npy")

    def test_2016_is_the_same_product_before_the_fire(self) -> None:
        e = bg.LAND_COVER_EPOCHS[2016]
        self.assertEqual(e.doi, "10.5281/zenodo.3518026")
        self.assertEqual(
            e.url,
            "https://zenodo.org/records/3518026/files/"
            "PROBAV_LC100_global_v3.0.1_2016-conso_Discrete-Classification-map_EPSG-4326.tif",
        )
        self.assertEqual(e.full_file_md5, "4cbbcec4b6d23af2d7358a47115a06d6")
        self.assertEqual(e.version, "v3.0.1 (2016-conso)")
        self.assertIn("epoch 2016", e.name)
        self.assertEqual(e.licence, bg.LAND_COVER_EPOCHS[2019].licence)
        self.assertEqual(bg.land_cover_cache_key("kresna", 2016), "cgls-lc100-2016/kresna-window.npy")


class WindowTest(unittest.TestCase):
    def test_grid_is_snapped_and_centred(self) -> None:
        w = bg.utm_window(678619.1, 4629805.2, size=512, cell_size_m=30.0)
        self.assertEqual(w.min_x % 30.0, 0.0)
        self.assertEqual(w.max_y % 30.0, 0.0)
        self.assertEqual(w.max_x - w.min_x, 512 * 30.0)
        self.assertEqual(w.max_y - w.min_y, 512 * 30.0)
        self.assertLessEqual(abs((w.min_x + w.max_x) / 2 - 678619.1), 30.0)
        self.assertLessEqual(abs((w.min_y + w.max_y) / 2 - 4629805.2), 30.0)

    def test_dem_tiles_cover_a_bounding_box(self) -> None:
        self.assertEqual(bg.dem_tiles(23.05, 41.70, 23.25, 41.90), ["N41_00_E023_00"])
        self.assertEqual(
            bg.dem_tiles(22.9, 41.9, 23.1, 42.1),
            ["N41_00_E022_00", "N41_00_E023_00", "N42_00_E022_00", "N42_00_E023_00"],
        )

    def test_kresna_tile_definition(self) -> None:
        t = bg.TILES["kresna"]
        self.assertEqual(t.name, "Kresna Gorge")
        self.assertEqual(t.epsg, 32634)
        self.assertEqual((t.size, t.cell_size_m), (512, 30.0))

    @unittest.skipUnless(HAVE_RASTERIO, "rasterio not installed")
    def test_kresna_bounds_in_lat_lon(self) -> None:
        b = bg.tile_bounds(bg.TILES["kresna"])
        lon_min, lat_min, lon_max, lat_max = b.lonlat
        self.assertTrue(lon_min < bg.TILES["kresna"].lon < lon_max)
        self.assertTrue(lat_min < bg.TILES["kresna"].lat < lat_max)
        self.assertAlmostEqual(lat_max - lat_min, 15.36 / 111.0, delta=0.01)  # about 15.36 km


class PinTest(unittest.TestCase):
    def test_matching_pin_passes_and_changed_source_fails(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "source.bin"
            f.write_bytes(b"copernicus")
            digest = hashlib.sha256(b"copernicus").hexdigest()
            bg.verify_pin(f, digest)  # no exception
            f.write_bytes(b"changed")
            with self.assertRaises(bg.PipelineError) as ctx:
                bg.verify_pin(f, digest)
            self.assertIn("SHA-256", str(ctx.exception))

    def test_missing_pin_fails_without_pin_flag(self) -> None:
        with self.assertRaises(bg.PipelineError):
            bg.require_pin({"sources": {}}, "copernicus-dem/x.tif")


class OutputTest(unittest.TestCase):
    def test_written_rasters_are_in_the_engine_subset(self) -> None:
        elevation = np.array([[100.0, 120.5], [90.25, 80.0]], dtype=np.float32)
        fuel = np.array([[1, 2], [3, 0]], dtype=np.uint8)
        w = bg.Window(600000.0, 4600000.0 - 60.0, 600060.0, 4600000.0)
        with tempfile.TemporaryDirectory() as d:
            files = bg.write_rasters(Path(d), elevation, fuel, w, 30.0, 32634)
            for name, dtype_tags in (("elevation.tif", (32, 3)), ("fuel.tif", (8, 1))):
                blob = (Path(d) / name).read_bytes()
                self.assertEqual(blob[:4], b"II*\x00")
                tags = read_tags(blob)
                self.assertEqual((tags[258][2], tags[339][2]), dtype_tags)
                self.assertEqual(tags[259][2], 1)  # uncompressed
                self.assertNotIn(322, tags)  # not tiled
                self.assertEqual(files[name], hashlib.sha256(blob).hexdigest())
            # GeoKeyDirectory names EPSG:32634
            blob = (Path(d) / "fuel.tif").read_bytes()
            keys_offset = read_tags(blob)[34735][2]
            keys = struct.unpack_from("<16H", blob, keys_offset)
            self.assertEqual(keys[-1], 32634)

    def test_manifest_fields(self) -> None:
        m = bg.build_manifest(
            bg.TILES["kresna"],
            bounds=bg.Bounds(bg.Window(0.0, 0.0, 15360.0, 15360.0), (23.0, 41.7, 23.2, 41.9)),
            checksums={"elevation.tif": "a" * 64, "fuel.tif": "b" * 64},
            sources=[{"name": "x", "version": "v", "url": "u", "retrieved": "2026-11-09", "sha256": "c" * 64}],
        )
        self.assertEqual(m["schema_version"], 1)
        self.assertEqual(m["tile"], "kresna")
        self.assertEqual(m["name"], "Kresna Gorge")
        self.assertEqual(m["crs"], "EPSG:32634")
        self.assertEqual((m["rows"], m["cols"], m["cell_size_m"]), (512, 512, 30.0))
        self.assertEqual(m["sources"][0]["sha256"], "c" * 64)
        self.assertEqual(set(m["checksums"]), {"elevation.tif", "fuel.tif"})
        json.dumps(m)  # serialisable


if __name__ == "__main__":
    unittest.main()
