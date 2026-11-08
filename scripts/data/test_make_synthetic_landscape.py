#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for make_synthetic_landscape.py (T-004). Standard library unittest plus numpy.

Run: python scripts/data/test_make_synthetic_landscape.py
Exit code 77 means numpy is missing and the test is skipped (CTest SKIP_RETURN_CODE).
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
    import numpy as np  # noqa: F401
except ImportError:
    print("numpy not installed; skipping")
    sys.exit(77)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_synthetic_landscape as gen  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
FIXTURE = REPO / "sim" / "tests" / "fixtures" / "landscape_small"


def read_tags(blob: bytes) -> dict[int, tuple[int, int, int]]:
    ifd = struct.unpack_from("<I", blob, 4)[0]
    count = struct.unpack_from("<H", blob, ifd)[0]
    tags = {}
    for i in range(count):
        tag, kind, n, value = struct.unpack_from("<HHII", blob, ifd + 2 + 12 * i)
        tags[tag] = (kind, n, value)
    return tags


class GeneratorTest(unittest.TestCase):
    def test_same_seed_gives_identical_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            gen.generate(7, 64, Path(a) / "x")
            gen.generate(7, 64, Path(b) / "x")
            for name in ("elevation.tif", "fuel.tif", "manifest.json"):
                self.assertEqual((Path(a) / "x" / name).read_bytes(), (Path(b) / "x" / name).read_bytes(), name)

    def test_different_seed_differs(self) -> None:
        e7, _ = gen.make_arrays(7, 64)
        e8, _ = gen.make_arrays(8, 64)
        self.assertFalse((e7 == e8).all())

    def test_value_ranges_and_classes(self) -> None:
        elevation, fuel = gen.make_arrays(7, 128)
        self.assertEqual(elevation.dtype, np.float32)
        self.assertGreaterEqual(float(elevation.min()), 0.0)
        self.assertLessEqual(float(elevation.max()), 600.0)
        self.assertGreater(float(elevation.max() - elevation.min()), 400.0)
        slope = np.abs(np.diff(elevation.astype(np.float64), axis=1)) / gen.CELL_SIZE_M
        self.assertGreater(float(slope.max()), 0.05)  # some slope
        self.assertTrue(set(np.unique(fuel).tolist()) <= {0, 1, 2, 3, 4})
        self.assertEqual(set(np.unique(fuel).tolist()), {0, 1, 2, 3, 4})  # every class appears

    def test_manifest_fields_and_checksums(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "synthetic-test"
            gen.generate(7, 32, out)
            m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(m["schema_version"], 1)
            self.assertEqual((m["rows"], m["cols"], m["cell_size_m"]), (32, 32, 30.0))
            self.assertEqual(m["sources"], ["synthetic"])
            self.assertEqual(m["generator"]["seed"], 7)
            self.assertEqual(m["generator"]["version"], gen.GENERATOR_VERSION)
            for name in ("elevation.tif", "fuel.tif"):
                self.assertEqual(m["checksums"][name], hashlib.sha256((out / name).read_bytes()).hexdigest())

    def test_geotiff_layout(self) -> None:
        elevation, fuel = gen.make_arrays(7, 16)
        tags = read_tags(gen.geotiff_bytes(elevation, 30.0))
        self.assertEqual(tags[258][2], 32)
        self.assertEqual(tags[339][2], 3)
        self.assertEqual(tags[259][2], 1)
        tags = read_tags(gen.geotiff_bytes(fuel, 30.0))
        self.assertEqual(tags[258][2], 8)
        self.assertEqual(tags[339][2], 1)
        self.assertEqual(sorted(tags), list(tags))  # ascending tag order

    def test_committed_fixture_matches_generator(self) -> None:
        m = json.loads((FIXTURE / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(m["generator"]["seed"], 7)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "landscape_small"
            fresh = gen.generate(7, 64, out)
        self.assertEqual(fresh["checksums"], m["checksums"])


if __name__ == "__main__":
    unittest.main()
