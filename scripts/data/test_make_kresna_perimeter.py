#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for make_kresna_perimeter.py (T-011a): dNBR and the burned mask, on synthetic arrays.

No network. Run: python scripts/data/test_make_kresna_perimeter.py
Exit code 77 means numpy or rasterio is missing and the test is skipped (CTest SKIP_RETURN_CODE).
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

try:
    import numpy as np
    import rasterio  # noqa: F401
except ImportError:
    print("numpy or rasterio not installed; skipping")
    sys.exit(77)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_kresna_perimeter as mk  # noqa: E402

N = 60


def scenes() -> tuple[dict, dict]:
    """Pre: NBR 0.5 everywhere. Post: burned (NBR -0.5, dNBR 1.0) in three patches."""
    pre = {"B08": np.full((N, N), 3000, "int16"), "B12": np.full((N, N), 1000, "int16"),
           "SCL": np.full((N, N), 4, "uint8")}
    post = {k: v.copy() for k, v in pre.items()}
    for rows, cols in ((slice(5, 45), slice(5, 45)),   # A: 40 x 40 = 1600 px, the fire
                       (slice(50, 53), slice(5, 8)),   # B: 3 x 3 = 9 px, a speck
                       (slice(50, 56), slice(50, 56))):  # C: 6 x 6 = 36 px, a small patch
        post["B08"][rows, cols], post["B12"][rows, cols] = 1000, 3000
    post["SCL"][20:22, 20:22] = 9  # cloud over 4 burned pixels of A
    return pre, post


class NbrTest(unittest.TestCase):
    def test_values_and_zero_denominator(self) -> None:
        out = mk.nbr(np.array([3000, 1000, 0]), np.array([1000, 3000, 0]))
        np.testing.assert_allclose(out, [0.5, -0.5, 0.0])


class BurnedMaskTest(unittest.TestCase):
    def test_dnbr(self) -> None:
        pre, post = scenes()
        _, dnbr = mk.burned_mask(pre, post, min_clump_px=1, min_component_px=1)
        self.assertAlmostEqual(dnbr[10, 10], 1.0)
        self.assertAlmostEqual(dnbr[0, 0], 0.0)

    def test_specks_small_patches_and_clouds_are_removed(self) -> None:
        pre, post = scenes()
        burned, _ = mk.burned_mask(pre, post, min_clump_px=25, min_component_px=100)
        self.assertEqual(int(burned.sum()), 1600 - 4)  # only A, without the clouded pixels
        self.assertEqual(int(burned[20:22, 20:22].sum()), 0)
        self.assertEqual(int(burned[50:56, 50:56].sum()), 0)

    def test_component_filter_off_keeps_the_small_patch(self) -> None:
        pre, post = scenes()
        burned, _ = mk.burned_mask(pre, post, min_clump_px=25, min_component_px=1)
        self.assertEqual(int(burned.sum()), 1596 + 36)  # A and C; the 9 px speck B is sieved

    def test_threshold_is_inclusive(self) -> None:
        pre, post = scenes()
        burned, _ = mk.burned_mask(pre, post, threshold=1.0, min_clump_px=1, min_component_px=1)
        self.assertEqual(int(burned.sum()), 1596 + 9 + 36)
        burned, _ = mk.burned_mask(pre, post, threshold=1.01, min_clump_px=1, min_component_px=1)
        self.assertEqual(int(burned.sum()), 0)


if __name__ == "__main__":
    unittest.main()
