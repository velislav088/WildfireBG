# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for bake_deck_data.py (T-091). The engine tests skip when an engine or the Kresna tile is absent."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bake_deck_data as bake  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
KRESNA = ROOT / "data/landscapes/kresna"
CPU = ROOT / "sim/build/Release/wildfire-sim.exe"
CUDA = ROOT / "sim/build-cuda/wildfire-sim.exe"

have_tile = (KRESNA / "elevation.tif").exists() and (KRESNA / "fuel.tif").exists()
needs_engine = pytest.mark.skipif(not (CPU.exists() and have_tile), reason="CPU engine or Kresna tile absent")
needs_cuda_engine = pytest.mark.skipif(not (CUDA.exists() and have_tile), reason="CUDA engine or Kresna tile absent")


def load_geojson():
    return json.loads((ROOT / "docs/data/kresna-2017-observed-scar.geojson").read_text(encoding="utf-8"))


def load_manifest():
    return json.loads((KRESNA / "manifest.json").read_text(encoding="utf-8"))


def test_member_seed_matches_derive_seed_rule():
    assert bake.member_seed(42, 0) == 42
    assert bake.member_seed(42, 1) == 42 + 0x9E3779B97F4A7C15
    assert bake.member_seed(2**64 - 1, 1) == (2**64 - 1 + 0x9E3779B97F4A7C15) % 2**64


def test_scar_rings_fall_on_the_grid_and_match_the_reported_area():
    rings = bake.scar_rings_to_grid(load_geojson(), load_manifest())
    assert rings
    assert all(0 <= r < 512 and 0 <= c < 512 for ring in rings for r, c in ring)
    area_ha = bake.polygon_area_cells(rings) * 0.09  # a 30 m cell is 0.09 ha
    assert abs(area_ha - 2175.6) / 2175.6 < 0.03


def test_max_pool_keeps_any_burned_cell():
    m = np.zeros((8, 8), np.uint8)
    m[5, 6] = 1
    assert bake.max_pool(m, 4).tolist() == [[0, 0], [0, 1]]


def test_counts_from_probability_round_trips():
    counts = np.array([[0, 1, 350, 500]], np.uint16)
    p = (counts / 500).astype(np.float32)
    assert bake.counts_from_probability(p, 500).tolist() == counts.tolist()


@needs_engine
def test_single_member_runs_reproduce_the_ensemble(tmp_path):
    request = {"ignition": {"row": 247, "col": 262}, "wind": {"speed_ms": 6.0, "toward_deg": 225.0}, "max_steps": 400}
    total = np.zeros((512, 512), np.uint16)
    for k in range(8):
        arrival = bake.run_member(CPU, KRESNA, request, seed=42, k=k, work=tmp_path)
        total += (arrival >= 0).astype(np.uint16)
    counts, _ = bake.run_ensemble(CPU, KRESNA, request, seed=42, size=8, work=tmp_path)
    assert (total == counts).all()


@needs_cuda_engine
def test_equivalence_case_is_the_reported_one(tmp_path):
    try:
        eq = bake.bake_equivalence(CPU, CUDA, KRESNA, work=tmp_path)
    except RuntimeError as error:
        if "no CUDA device" in str(error):
            pytest.skip("the CUDA engine is built but no GPU is visible to this process")
        raise
    assert eq["meta"]["burned"] == [58210, 59165, 58392]
    assert eq["meta"]["max_diff"] == [0, 0, 0]


def test_model_parameters_come_from_the_config():
    m = bake.model_parameters()
    assert m["wind_coefficient"] == 0.07 and m["slope_coefficient"] == 1.5
    assert m["fuel_moisture_fraction"] == 0.30 and m["max_ignition_probability"] == 0.95
    assert m["fuel"]["1"] == {"name": "grass", "base_ignition": 0.45, "burn_steps": 3}


def test_equivalence_is_reused_when_cuda_cannot_run(tmp_path):
    (tmp_path / "equiv_cpu.u16").write_bytes(b"\0\0")
    (tmp_path / "equiv_gpu.u16").write_bytes(b"\0\0")
    old = {"equivalence": {"burned": [58210, 59165, 58392], "max_diff": [0, 0, 0]}}
    (tmp_path / "meta.json").write_text(json.dumps(old), encoding="utf-8")
    eq = bake.reuse_equivalence(tmp_path)
    assert eq["burned"] == [58210, 59165, 58392] and eq["reused"] is True
    (tmp_path / "equiv_gpu.u16").unlink()
    assert bake.reuse_equivalence(tmp_path) is None


def test_a_bake_without_equivalence_maps_fails_clearly(tmp_path):
    with pytest.raises(RuntimeError, match="CUDA"):
        bake.require_equivalence(None)


def test_a_nonzero_cpu_gpu_difference_fails_the_bake():
    with pytest.raises(RuntimeError, match="differ"):
        bake.require_equivalence({"max_diff": [0, 0.004, 0], "burned": [1, 2, 3]})
    assert bake.require_equivalence({"max_diff": [0, 0, 0], "burned": [1, 2, 3]})["max_diff"] == [0, 0, 0]


def test_a_rejected_equivalence_does_not_replace_the_cached_maps(tmp_path):
    (tmp_path / "equiv_cpu.u16").write_bytes(b"old")
    (tmp_path / "equiv_gpu.u16").write_bytes(b"old")
    bad = {"meta": {"max_diff": [0, 0.01, 0], "burned": [1, 2, 3]},
           "cpu": np.zeros(4, np.uint16), "gpu": np.ones(4, np.uint16)}
    with pytest.raises(RuntimeError):
        bake.write_equivalence(tmp_path, bad)
    assert (tmp_path / "equiv_cpu.u16").read_bytes() == b"old"
    assert (tmp_path / "equiv_gpu.u16").read_bytes() == b"old"


def _cached(tmp_path):
    (tmp_path / "equiv_cpu.u16").write_bytes(b"\0\0")
    (tmp_path / "equiv_gpu.u16").write_bytes(b"\0\0")
    (tmp_path / "meta.json").write_text(json.dumps({"equivalence": {"burned": [1, 2, 3], "max_diff": [0, 0, 0]}}),
                                        encoding="utf-8")


def test_a_fresh_cpu_gpu_mismatch_fails_even_with_cached_maps(tmp_path):
    _cached(tmp_path)
    bad = {"meta": {"max_diff": [0, 0.01, 0], "burned": [1, 2, 3]}, "cpu": np.zeros(1, np.uint16),
           "gpu": np.ones(1, np.uint16)}
    with pytest.raises(RuntimeError, match="differ"):
        bake.equivalence_or_reuse(tmp_path, lambda: bad)


def test_an_unusable_gpu_reuses_the_cached_maps(tmp_path):
    _cached(tmp_path)

    def no_device():
        raise bake.CudaUnavailable("engine failed (5): cuda: no CUDA device found")

    assert bake.equivalence_or_reuse(tmp_path, no_device)["reused"] is True


def _fake_runs(monkeypatch, plan):
    """plan: (seed, device) -> counts array or an exception to raise."""
    def run(exe, landscape, request, seed, size, work, device="cpu"):
        r = plan[(seed, device)]
        if isinstance(r, Exception):
            raise r
        return r, {"runtime_ms": 1, "device": device}
    monkeypatch.setattr(bake, "run_ensemble", run)


def test_a_mismatch_on_one_seed_fails_before_a_later_cuda_failure(monkeypatch, tmp_path):
    _cached(tmp_path)
    same, other = np.zeros(4, np.uint16), np.ones(4, np.uint16)
    _fake_runs(monkeypatch, {(11, "cpu"): same, (11, "cuda"): other,
                             (22, "cpu"): same, (22, "cuda"): bake.EngineError(5, "engine_error", "cuda: no CUDA device found", "")})
    with pytest.raises(bake.EquivalenceError):
        bake.equivalence_or_reuse(tmp_path, lambda: bake.bake_equivalence("cpu", "cuda", tmp_path, tmp_path))


def test_a_cpu_engine_failure_is_not_covered_by_the_cache(monkeypatch, tmp_path):
    _cached(tmp_path)
    _fake_runs(monkeypatch, {(11, "cpu"): bake.EngineError(3, "landscape_error", "fuel.tif missing", "")})
    with pytest.raises(RuntimeError, match="landscape_error"):
        bake.equivalence_or_reuse(tmp_path, lambda: bake.bake_equivalence("cpu", "cuda", tmp_path, tmp_path))


def _engine_exits(monkeypatch, code, error, message):
    import subprocess

    line = json.dumps({"status": "failed", "exit_code": code, "error": error, "message": message})
    monkeypatch.setattr(bake.subprocess, "run",
                        lambda *a, **k: subprocess.CompletedProcess(a, code, stdout=line + "\n", stderr=""))


@pytest.mark.parametrize("code,error,message,unavailable", [
    (5, "engine_error", "cuda: no CUDA device found", True),
    (5, "engine_error", "out of memory in the CPU engine", False),
    (3, "landscape_error", "fuel.tif missing", False),
    (2, "invalid_request", "unknown field", False),
])
def test_only_the_engines_cuda_failure_counts_as_unavailable(monkeypatch, tmp_path, code, error, message, unavailable):
    _engine_exits(monkeypatch, code, error, message)
    with pytest.raises(bake.EngineError) as caught:
        bake._engine(Path("wildfire-sim"), tmp_path, {"ignition": {"row": 1, "col": 1}}, tmp_path, "cuda")
    assert caught.value.exit_code == code
    assert bake.cuda_unavailable(caught.value) is unavailable
