# SPDX-License-Identifier: GPL-3.0-or-later
"""The committed relief (web/public/terrain/kresna/) keeps every burned cell of the run."""
import json
from pathlib import Path

import numpy as np
import pytest

PIL = pytest.importorskip("PIL.Image")

ROOT = Path(__file__).resolve().parents[2]
TERRAIN = ROOT / "web" / "public" / "terrain" / "kresna"


def _rgba(name: str) -> np.ndarray:
    return np.asarray(PIL.open(TERRAIN / name).convert("RGBA")).astype(np.int64)


def test_every_cell_with_an_arrival_has_a_probability():
    # Eight-bit rounding once stored the rarest burned cells as 0, and the replay hid them.
    arrival = _rgba("arrival.png")
    arrived = arrival[..., 0] * 256 + arrival[..., 1] > 0
    burned = _rgba("probability.png")[..., 0] > 0
    assert (arrived == burned).all()


def test_the_baked_cells_add_up_to_the_recorded_area():
    meta = json.loads((TERRAIN / "meta.json").read_text(encoding="utf-8"))
    burned = int((_rgba("probability.png")[..., 0] > 0).sum())
    assert round(burned * meta["cell_size_m"] ** 2 / 1e4) == meta["burned_ha"]["any"]
