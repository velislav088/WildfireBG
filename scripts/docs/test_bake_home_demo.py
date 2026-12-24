# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for bake_home_demo.py (WIL-199): the home page's demo run on the calibrated model."""

import inspect
import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest
import rasterio
import yaml

Image = pytest.importorskip("PIL.Image")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bake_deck_data as deck  # noqa: E402
import bake_home_demo as home  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
KRESNA = ROOT / "data/landscapes/kresna"
ENGINE = ROOT / "sim/build/Release/wildfire-sim.exe"
LIVE = yaml.safe_load((ROOT / "config/spread_model.yaml").read_text(encoding="utf-8"))

needs_tile = pytest.mark.skipif(not (KRESNA / "fuel.tif").exists(), reason="Kresna tile absent")
needs_engine = pytest.mark.skipif(not ENGINE.exists(), reason="CPU engine absent")


def test_demo_request_is_schema2_1800_steps():
    request = home.demo_request(30.0, LIVE)
    assert request["schema_version"] == 2
    assert request["max_steps"] == 1800
    assert request["ignition"] == {"row": 148, "col": 346}
    assert request["wind"] == {"speed_ms": 6.0, "toward_deg": 225.0}


def test_demo_request_follows_the_cell_size():
    assert home.demo_request(60.0, LIVE)["max_steps"] == 900


@needs_tile
def test_ignition_is_grass():
    import rasterio

    with rasterio.open(KRESNA / "fuel.tif") as f:
        fuel = f.read(1)
    assert fuel[home.DEMO["ignition"]["row"], home.DEMO["ignition"]["col"]] == 1


def test_ramp_matches_web():
    source = (ROOT / "web/src/map/colorRamp.ts").read_text(encoding="utf-8")
    block = re.search(r"const stops = \[(.*?)\] as const", source, re.S).group(1)
    stops = [tuple(int(v) for v in m) for m in re.findall(r"\[(\d+), (\d+), (\d+)\]", block)]
    assert len(stops) == 5
    assert [tuple(s) for s in home.RAMP] == stops


def test_colours_follow_the_ramp_and_leave_unburnt_cells_clear():
    rgba = home.colour(np.array([[0.0, 0.25, 0.125, 1.0]]))
    assert rgba[0, 0, 3] == 0
    assert rgba[0, 1].tolist() == [59, 82, 139, 255]
    assert rgba[0, 2].tolist() == [64, 42, 112, 255]
    assert rgba[0, 3].tolist() == [253, 231, 37, 255]


@pytest.mark.parametrize("burned", [
    {"p50": 19, "any": 400},      # a few cells: nothing to look at
    {"p50": 2001, "any": 9000},   # the whole tile
    {"p50": 300, "any": 300},     # no spread between members
])
def test_area_gate_refuses_a_misleading_demo(burned):
    with pytest.raises(SystemExit, match=str(burned["p50"])):
        home.require_area(burned)


def test_area_gate_accepts_a_usable_demo():
    home.require_area({"p50": 20, "any": 21})
    home.require_area({"p50": 2000, "any": 4000})


@pytest.mark.parametrize("cells, area", [(55, "19.80"), (5556, "2000.16")])
def test_the_gate_reads_the_area_before_rounding(tmp_path, monkeypatch, cells, area):
    # Both round into the 20 to 2,000 ha range. A baked cell is 60 m, or 0.36 ha.
    side = 512
    tile = tmp_path / "tile"
    tile.mkdir()
    (tile / "manifest.json").write_text(json.dumps(
        {"rows": side, "cols": side, "cell_size_m": 30.0, "bounds": {"utm": [0, 0, 1, 1]}}), encoding="utf-8")
    for name, dtype in (("elevation", "float32"), ("fuel", "uint8")):
        with rasterio.open(tile / f"{name}.tif", "w", driver="GTiff", height=side, width=side,
                           count=1, dtype=dtype) as f:
            f.write(np.arange(side * side).reshape(side, side).astype(dtype), 1)
    burned = np.zeros((side // 2) ** 2, bool)
    burned[:cells] = True
    burned = burned.reshape(side // 2, -1).repeat(2, 0).repeat(2, 1)
    counts = burned * home.SIZE
    counts[-2:, -2:] = 1  # one more cell burns rarely, so only the area can refuse the run
    info = {"arrival": np.where(counts > 0, 1.0, -1.0), "time_step_s": 6, "model_version": "x",
            "device": "cpu", "runtime_ms": 1}
    monkeypatch.setattr(home, "run_ensemble", lambda *a, **k: (counts, info))
    with pytest.raises(SystemExit, match=area):
        home.bake_demo(ENGINE, tile, tmp_path / "out", tmp_path / "poster.png")
    assert not (tmp_path / "out").exists()


def test_bake_deck_data_default_config_is_0_3():
    # The deck stays a record of model 0.3: threading a config through must not change its default.
    assert deck.CONFIG.name == "spread_model-0.3.yaml"
    for f in (deck._engine, deck.run_ensemble):
        assert inspect.signature(f).parameters["config"].default == deck.CONFIG
        assert inspect.signature(f).parameters["cli_max_steps"].default is None


@needs_tile
@needs_engine
def test_the_live_engine_accepts_the_demo_request(tmp_path):
    request = home.demo_request(30.0, LIVE)
    counts, info = deck.run_ensemble(ENGINE, KRESNA, request, 42, 2, tmp_path,
                                     config=home.CONFIG, cli_max_steps=request["max_steps"])
    assert counts[148, 346] == 2  # the ignition burns in every member
    assert info["time_step_s"] == 6
    assert info["model_version"] == "0.4-calibrated"


def test_the_committed_demo_is_this_run_and_passes_the_gate():
    folder = ROOT / "web/public/terrain/kresna-demo"
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    row, col = home.DEMO["ignition"]["row"], home.DEMO["ignition"]["col"]
    assert meta["ignition"] == {"row": row / 2, "col": col / 2}
    assert meta["demo"]["model_version"] == LIVE["model_version"]
    assert meta["demo"]["max_steps"] == home.demo_request(30.0, LIVE)["max_steps"]
    assert meta["demo"]["time_step_s"] == 6 and "time_step_s" not in meta

    def pixels(name):
        return np.asarray(Image.open(folder / name).convert("RGB")).astype(np.int64)

    # The area is measured on the picture that is replayed, not read from meta.json. A stored value is
    # rint(p * 255), at least 1 where any member burned, so 128 and more is p >= 0.5.
    burned = pixels("probability.png")[..., 0]
    cell_ha = meta["cell_size_m"] ** 2 / 10_000
    area = {"p50": (burned >= 128).sum() * cell_ha, "any": (burned > 0).sum() * cell_ha}
    home.require_area(area)
    assert {name: round(value) for name, value in area.items()} == meta["burned_ha"]

    assert meta["arrival"]["scale"] == home.ARRIVAL_SCALE  # another scale replays at another speed
    arrival = pixels("arrival.png")
    arrived = arrival[..., 0] * 256 + arrival[..., 1]
    assert ((arrived > 0) == (burned > 0)).all()
    assert arrived.max() <= meta["demo"]["max_steps"] * meta["arrival"]["scale"] + 1
