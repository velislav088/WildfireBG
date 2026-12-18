# SPDX-License-Identifier: GPL-3.0-or-later
"""The committed relief (web/public/terrain/kresna/) keeps every burned cell of the run."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

PIL = pytest.importorskip("PIL.Image")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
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


# --- Arrival scale (WIL-199): a run of more than 655 steps must not wrap in 16 bits ---

def _deck(tmp_path: Path, max_steps: int, arrival_steps: float, schema2: bool) -> Path:
    from bake_web_terrain import SOURCE

    deck = tmp_path / "deck"
    deck.mkdir()
    np.arange(SOURCE * SOURCE, dtype="<f4").reshape(SOURCE, SOURCE).tofile(deck / "elevation.f32")
    np.ones((SOURCE, SOURCE), "u1").tofile(deck / "fuel.u8")
    counts = np.zeros((SOURCE, SOURCE), "<u2")
    counts[10, 10] = 5
    counts.tofile(deck / "demo_counts.u16")
    arrival = np.full((SOURCE, SOURCE), -1.0, "<f4")
    arrival[10, 10] = arrival_steps
    arrival.astype("<f4").tofile(deck / "demo_arrival.f32")
    meta = {
        "rows": SOURCE, "cols": SOURCE, "cell_size_m": 30.0, "bounds_utm": [0, 0, 1, 1],
        "ignition": {"row": 10, "col": 10}, "wind": {"speed_ms": 6.0, "toward_deg": 225.0},
        "demo": {"seed": 42, "size": 5, "max_steps": max_steps},
        "fuel": {}, "scar": {"area_ha": 1.0, "rings": []},
    }
    if not schema2:
        meta["time_step_s"] = 12
        meta["model"] = {}
    (deck / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return deck


def _decode(out: Path, scale: int) -> float:
    px = np.asarray(PIL.open(out / "arrival.png").convert("RGBA")).astype(np.int64)
    raw = px[5, 5, 0] * 256 + px[5, 5, 1]  # (10, 10) of 512 -> (5, 5) of 256
    return (raw - 1) / scale


def test_arrival_scale_round_trip(tmp_path):
    import bake_web_terrain as b

    out = tmp_path / "out"
    meta = b.bake(_deck(tmp_path, 1800, 1800.0, True), out, arrival_scale=10)
    assert meta["arrival"]["scale"] == 10
    assert "* 10 + 1" in meta["arrival"]["encoding"]
    assert _decode(out, 10) == 1800


def test_refuses_arrival_overflow(tmp_path):
    import bake_web_terrain as b

    with pytest.raises(SystemExit):
        b.bake(_deck(tmp_path, 1800, 1800.0, True), tmp_path / "out", arrival_scale=100)


def test_default_scale_is_100_and_unchanged(tmp_path):
    import bake_web_terrain as b

    out = tmp_path / "out"
    meta = b.bake(_deck(tmp_path, 400, 400.0, False), out)
    assert meta["arrival"]["scale"] == 100
    assert _decode(out, 100) == 400
    assert meta["time_step_s"] == 12  # a schema 1 source keeps its step


def test_schema2_source_has_no_top_level_step(tmp_path):
    import bake_web_terrain as b

    meta = b.bake(_deck(tmp_path, 1800, 10.0, True), tmp_path / "out", arrival_scale=10)
    assert "time_step_s" not in meta and "model" not in meta
