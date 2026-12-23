# SPDX-License-Identifier: GPL-3.0-or-later
"""Bake the data of the motion deck (T-091) from the real engine on the Kresna tile.

Every map that moves on a slide is engine output for settings the report names: the demo run (also
the primary Kresna 2017 run: row 247, column 262, 6 m/s toward 225 degrees, seed 42, 500 members,
400 steps), single members of that ensemble, and the report's Kresna CPU/GPU equivalence case.
Nothing here is committed; the output goes to dist-docs/deck-data/.

The deck shows model 0.3-provisional: its browser copy of the model (docs/presentation/deck/lib/model.js)
has one wind and one slope coefficient and a fixed step, as schema 1 does. So the bake reads
config/spread_model-0.3.yaml, not the live config.

    python scripts/docs/bake_deck_data.py --engine sim/build/Release/wildfire-sim.exe \
        --cuda-engine sim/build-cuda/wildfire-sim.exe --landscape data/landscapes/kresna \
        --out dist-docs/deck-data
"""

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import rasterio
import yaml
from rasterio.warp import transform as warp_transform

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config/spread_model-0.3.yaml"
SCAR = ROOT / "docs/data/kresna-2017-observed-scar.geojson"
GAMMA = 0x9E3779B97F4A7C15
MASK64 = 2**64 - 1

DEMO = {"ignition": {"row": 247, "col": 262}, "wind": {"speed_ms": 6.0, "toward_deg": 225.0}, "max_steps": 400}
DEMO_SEED, DEMO_SIZE = 42, 500
EQUIVALENCE = {"ignition": {"row": 256, "col": 256}, "wind": {"speed_ms": 6.0, "toward_deg": 45.0}, "max_steps": 400}
EQUIVALENCE_SEEDS = [11, 22, 33]
SINGLE_MEMBERS = [0, 1, 2]
THUMBS, THUMB_FACTOR = 48, 4


def member_seed(seed: int, k: int) -> int:
    """The request seed whose member 0 is member k of `seed` (derive_seed uses (k + 1) * gamma)."""
    return (seed + k * GAMMA) & MASK64


def max_pool(mask: np.ndarray, factor: int) -> np.ndarray:
    rows, cols = mask.shape
    return mask.reshape(rows // factor, factor, cols // factor, factor).max(axis=(1, 3)).astype(np.uint8)


def counts_from_probability(p: np.ndarray, n: int) -> np.ndarray:
    return np.rint(np.asarray(p, np.float64) * n).astype(np.uint16)


def scar_rings_to_grid(geojson: dict, manifest: dict) -> list:
    """Every ring of the scar as (row, col) points in continuous grid coordinates."""
    xmin, _ymin, _xmax, ymax = manifest["bounds"]["utm"]
    size = manifest["cell_size_m"]
    rings = []
    for feature in geojson["features"]:
        geometry = feature["geometry"]
        polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
        for polygon in polygons:
            for ring in polygon:
                lons, lats = zip(*ring)
                xs, ys = warp_transform("EPSG:4326", manifest["crs"], list(lons), list(lats))
                rings.append([((ymax - y) / size, (x - xmin) / size) for x, y in zip(xs, ys)])
    return rings


def _signed_area(ring: list) -> float:
    return 0.5 * sum(r0 * c1 - r1 * c0 for (r0, c0), (r1, c1) in zip(ring, ring[1:] + ring[:1]))


def polygon_area_cells(rings: list) -> float:
    """Area in cells; holes are wound against their outer ring, so the signed sum subtracts them."""
    return abs(sum(_signed_area(ring) for ring in rings))


class EngineError(RuntimeError):
    """wildfire-sim exited non-zero. exit_code, error and message come from its JSON summary line
    (sim/README.md, docs/engine-interface.md "Exit codes")."""

    def __init__(self, exit_code: int, error: str, message: str, output: str):
        super().__init__(f"engine failed ({exit_code}, {error}): {message}\n{output}")
        self.exit_code, self.error, self.message = exit_code, error, message


def cuda_unavailable(error: EngineError) -> bool:
    """The engine's documented failure when CUDA cannot run: exit 5, engine_error, a message "cuda: ..."."""
    return error.exit_code == 5 and error.error == "engine_error" and error.message.startswith("cuda:")


def _summary(stdout: str) -> dict:
    for line in reversed(stdout.splitlines()):
        try:
            data = json.loads(line)
        except ValueError:
            continue
        if isinstance(data, dict) and "exit_code" in data:
            return data
    return {}


def _engine(exe: Path, landscape: Path, request: dict, work: Path, device: str = "cpu",
            config: Path = CONFIG, cli_max_steps: int | None = None) -> tuple:
    run = Path(tempfile.mkdtemp(dir=work))
    (run / "request.json").write_text(json.dumps({"schema_version": 1, **request}), encoding="utf-8")
    out = run / "out"
    out.mkdir()
    cmd = [str(exe), "run", "--config", str(config), "--request", str(run / "request.json"),
           "--landscape", str(landscape), "--out", str(out), "--device", device]
    if cli_max_steps is not None:
        cmd += ["--max-steps", str(cli_max_steps)]
    done = subprocess.run(cmd, capture_output=True, text=True)
    if done.returncode != 0:
        summary = _summary(done.stdout)
        raise EngineError(done.returncode, summary.get("error", ""), summary.get("message", ""), done.stdout + done.stderr)
    with rasterio.open(out / "burn_probability.tif") as f:
        p = f.read(1)
    with rasterio.open(out / "arrival_time_mean.tif") as f:
        arrival = f.read(1)
    manifest = json.loads((out / "run_manifest.json").read_text(encoding="utf-8"))
    shutil.rmtree(run, ignore_errors=True)
    return p, arrival, manifest


def run_member(exe: Path, landscape: Path, request: dict, seed: int, k: int, work: Path) -> np.ndarray:
    """Arrival step of every cell in member k of the `seed` ensemble; -1 where it did not burn."""
    req = {**request, "ensemble": {"size": 1, "seed": member_seed(seed, k)}}
    _p, arrival, _m = _engine(exe, landscape, req, work)
    return np.where(arrival >= 0, np.rint(arrival), -1).astype(np.int16)


def run_ensemble(exe: Path, landscape: Path, request: dict, seed: int, size: int, work: Path,
                 device: str = "cpu", config: Path = CONFIG, cli_max_steps: int | None = None) -> tuple:
    req = {**request, "ensemble": {"size": size, "seed": seed}}
    p, arrival, manifest = _engine(exe, landscape, req, work, device, config, cli_max_steps)
    info = {"arrival": arrival.astype(np.float32), "runtime_ms": manifest.get("runtime_ms"),
            "device": manifest.get("device"), "time_step_s": manifest.get("time_step_s"),
            "model_version": manifest.get("model_version")}
    return counts_from_probability(p, size), info


class EquivalenceError(RuntimeError):
    """The CPU and GPU maps differ: never covered by reusing an earlier bake."""


class CudaUnavailable(RuntimeError):
    """The CUDA engine could not run (no device, a driver error): the only case an earlier bake covers."""


def bake_equivalence(cpu: Path, cuda: Path, landscape: Path, work: Path) -> dict:
    """The report's Kresna equivalence case: CPU against CUDA for seeds 11, 22 and 33.
    Stops at the first seed whose maps differ; a CUDA engine that cannot run is CudaUnavailable,
    any other failure (the CPU engine, the landscape) propagates as it is."""
    meta = {**EQUIVALENCE, "size": DEMO_SIZE, "seeds": EQUIVALENCE_SEEDS, "burned": [], "max_diff": [],
            "cpu_ms": [], "gpu_ms": [], "gpu_name": None}
    first = None
    for seed in EQUIVALENCE_SEEDS:
        c, ci = run_ensemble(cpu, landscape, EQUIVALENCE, seed, DEMO_SIZE, work, "cpu")
        try:
            g, gi = run_ensemble(cuda, landscape, EQUIVALENCE, seed, DEMO_SIZE, work, "cuda")
        except EngineError as error:
            if cuda_unavailable(error):
                raise CudaUnavailable(str(error)) from error
            raise
        meta["burned"].append(int((c > 0).sum()))
        diff = np.abs(c.astype(np.int32) - g.astype(np.int32)).max() / DEMO_SIZE
        meta["max_diff"].append(int(diff) if diff == 0 else float(diff))
        require_equivalence(meta)  # the first differing seed fails at once
        meta["cpu_ms"].append(ci["runtime_ms"])
        meta["gpu_ms"].append(gi["runtime_ms"])
        meta["gpu_name"] = gi["device"]
        if first is None:
            first = (c, g)
    return {"meta": meta, "cpu": first[0], "gpu": first[1]}


def model_parameters() -> dict:
    """The parameters the deck's browser copy of the model needs, read from the engine's config."""
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    return {
        "wind_coefficient": config["wind_coefficient"],
        "slope_coefficient": config["slope_coefficient"],
        "fuel_moisture_fraction": config["fuel_moisture_fraction"],
        "max_ignition_probability": config["max_ignition_probability"],
        "fuel": {str(code): {"name": f["name"], "base_ignition": f["base_ignition"], "burn_steps": f["burn_steps"]}
                 for code, f in config["fuel_classes"].items()},
    }


def require_equivalence(eq: dict | None) -> dict:
    """The CPU/GPU slide needs the maps and shows a difference of 0: fail the bake otherwise."""
    if eq is None:
        raise RuntimeError("the CPU/GPU slide needs the equivalence maps: run the bake once with a working "
                           "CUDA engine (--cuda-engine); later bakes can reuse them")
    if any(d != 0 for d in eq["max_diff"]):
        raise EquivalenceError(f"the CPU and GPU maps differ (max_diff {eq['max_diff']}); the slide says 0")
    return eq


def write_equivalence(out: Path, eq: dict) -> dict:
    """Checks a new CPU/GPU pair before it replaces the cached maps, so a rejected run never
    poisons a later bake that reuses them."""
    require_equivalence(eq["meta"])
    eq["cpu"].astype("<u2").tofile(out / "equiv_cpu.u16")
    eq["gpu"].astype("<u2").tofile(out / "equiv_gpu.u16")
    return eq["meta"]


def equivalence_or_reuse(out: Path, compute) -> dict:
    """A new CPU/GPU pair when the CUDA engine runs; the cached pair only when it cannot run at all.
    A pair that runs but differs fails the bake."""
    if compute is not None:
        try:
            eq = compute()
        except CudaUnavailable as error:
            print(f"CUDA run failed ({error.args[0].splitlines()[0][:80]}); reusing the earlier equivalence")
        else:
            return write_equivalence(out, eq)
    return require_equivalence(reuse_equivalence(out))


def reuse_equivalence(out: Path) -> dict | None:
    """The equivalence block of an earlier bake, if its two rasters are still in `out`.

    Used when the CUDA engine cannot run in this session (no device visible); the rasters were made
    by a CUDA run that matched the report's burned-cell counts.
    """
    meta = out / "meta.json"
    if not (meta.exists() and (out / "equiv_cpu.u16").exists() and (out / "equiv_gpu.u16").exists()):
        return None
    eq = json.loads(meta.read_text(encoding="utf-8")).get("equivalence")
    return {**eq, "reused": True} if eq else None


def _fuel_classes() -> dict:
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    classes = {str(code): {"name": f["name"], "burn_steps": f["burn_steps"]}
               for code, f in config["fuel_classes"].items()}
    return {"fuel": classes, "time_step_s": config["time_step_s"], "model": model_parameters()}


def bake(engine: Path, cuda_engine: Path | None, landscape: Path, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp())
    manifest = json.loads((landscape / "manifest.json").read_text(encoding="utf-8"))
    with rasterio.open(landscape / "elevation.tif") as f:
        f.read(1).astype("<f4").tofile(out / "elevation.f32")
    with rasterio.open(landscape / "fuel.tif") as f:
        f.read(1).astype(np.uint8).tofile(out / "fuel.u8")

    counts, info = run_ensemble(engine, landscape, DEMO, DEMO_SEED, DEMO_SIZE, work)
    counts.astype("<u2").tofile(out / "demo_counts.u16")
    info["arrival"].astype("<f4").tofile(out / "demo_arrival.f32")

    thumbs = []
    for k in range(THUMBS):
        arrival = run_member(engine, landscape, DEMO, DEMO_SEED, k, work)
        if k in SINGLE_MEMBERS:
            arrival.astype("<i2").tofile(out / f"member_{k}.i16")
        thumbs.append(max_pool((arrival >= 0).astype(np.uint8), THUMB_FACTOR))
    np.stack(thumbs).tofile(out / "thumbs.u8")

    check, _ = run_ensemble(engine, landscape, DEMO, DEMO_SEED, 20, work)
    check.astype("<u2").tofile(out / "check20_counts.u16")

    compute = (lambda: bake_equivalence(engine, cuda_engine, landscape, work)) if cuda_engine else None
    equivalence = equivalence_or_reuse(out, compute)

    rings = scar_rings_to_grid(json.loads(SCAR.read_text(encoding="utf-8")), manifest)
    meta = {
        "rows": manifest["rows"], "cols": manifest["cols"], "cell_size_m": manifest["cell_size_m"],
        "bounds_utm": manifest["bounds"]["utm"], "ignition": DEMO["ignition"], "wind": DEMO["wind"],
        "demo": {"seed": DEMO_SEED, "size": DEMO_SIZE, "max_steps": DEMO["max_steps"],
                 "device": info["device"], "runtime_ms": info["runtime_ms"]},
        **_fuel_classes(),
        "members": SINGLE_MEMBERS, "thumbs": {"n": THUMBS, "size": manifest["rows"] // THUMB_FACTOR},
        "equivalence": equivalence,
        "scar": {"rings": [[[round(r, 2), round(c, 2)] for r, c in ring] for ring in rings],
                 "area_ha": round(polygon_area_cells(rings) * manifest["cell_size_m"] ** 2 / 10_000, 1)},
        "sources": {"landscape": manifest.get("checksums"), "scar": SCAR.name, "config": CONFIG.name},
    }
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)
    return meta


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--engine", type=Path, default=ROOT / "sim/build/Release/wildfire-sim.exe")
    parser.add_argument("--cuda-engine", type=Path, default=ROOT / "sim/build-cuda/wildfire-sim.exe")
    parser.add_argument("--landscape", type=Path, default=ROOT / "data/landscapes/kresna")
    parser.add_argument("--out", type=Path, default=ROOT / "dist-docs/deck-data")
    args = parser.parse_args()
    cuda = args.cuda_engine if args.cuda_engine.exists() else None
    result = bake(args.engine, cuda, args.landscape, args.out)
    print(json.dumps({"out": str(args.out), "equivalence": result["equivalence"], "scar_ha": result["scar"]["area_ha"]}))
