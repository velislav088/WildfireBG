# SPDX-License-Identifier: GPL-3.0-or-later
"""Calibrate the spread model to published spread rates (ADR-0029, section 1 and Amendments 1 and 2).

Fits, per fuel class, `burn_steps` and, together, `base_ignition`, `wind_coefficient` and
`slope_coefficient`, so that the model's median head-fire speed matches `fire_targets.py`.

On uniform ground with the wind blowing straight upslope, the ignition probability toward a
neighbour at angle theta from the wind is min(base * exp(cos(theta) * k), 0.95), with
k = wind_coefficient * V + slope_coefficient * tan(slope). So the speed depends only on
(burn_steps, base, k). The runner measures a table of it with the engine. The fit interpolates in
the table, and engine runs with the fitted values decide pass or fail.

Needs numpy, PyYAML and, for the runner, rasterio.
"""

from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fire_targets

STEP_S_PER_M = 0.2
CUTOFF_M_PER_MIN = 240.0
DOMAIN_WIND_MS = (2.0, 12.0)
MAX_BURN_STEPS = 100000
LADDER_FACTORS = (1, 2, 4, 8, 16)

# Probe landscape: one class, a plane rising east, ignition near the west edge, wind toward the east.
PROBE_ROWS, PROBE_COLS = 61, 161
IGNITION_ROW, IGNITION_COL = 30, 20
BAND = 3  # rows each side of the wind axis
THRESHOLD = 0.5
EDGE_FRONT = 135  # fronts at or beyond this many cells are too close to the east edge
STALLED_FRONT = 10  # a last front under this many cells means the point stalled
MIN_STEPS, MAX_RUN_STEPS = 60, 45000
TRAVEL_CELLS = 60

# Amendment 2: the objective is the sum of the eighth powers of the log errors, close to minimising
# the worst point. A stalled prediction costs as much as a speed off by a factor of a million.
FIT_POWER = 8
STALL_COST = abs(math.log(1e-6)) ** FIT_POWER
WC_RANGE, WC_STEP = (0.0, 0.40), 0.01
SC_RANGE, SC_STEP = (0.0, 8.0), 0.1


def cells_per_step(m_per_min: float) -> float:
    """A speed in cells per step; the same on every grid, because the step scales with the cell."""
    return m_per_min * STEP_S_PER_M / 60.0


def burn_steps_floor(v_min_m_per_min: float) -> int:
    """Steps the front needs to cross a cell at the class's slowest counted target (Amendment 1)."""
    return math.ceil(60.0 / (v_min_m_per_min * STEP_S_PER_M))


def ladder(floor: int) -> list[int]:
    out: list[int] = []
    for f in LADDER_FACTORS:
        value = min(floor * f, MAX_BURN_STEPS)
        if value not in out:
            out.append(value)
    return out


def counted(wind_ms: float, target_m_per_min: float) -> bool:
    """Whether a sweep point enters the fit and the pass bound (ADR-0029, items 1, 4 and 5)."""
    return DOMAIN_WIND_MS[0] <= wind_ms <= DOMAIN_WIND_MS[1] and target_m_per_min <= CUTOFF_M_PER_MIN


def relative_error(measured: float, target: float) -> float:
    return abs(measured - target) / target


def passes(errors: list[float]) -> bool:
    """Median absolute relative error at most 25 %, and none above 50 % (ADR-0029, item 5)."""
    return bool(errors) and float(np.median(errors)) <= 0.25 and max(errors) <= 0.50


def median_front(p: np.ndarray) -> int:
    """Farthest cell east of the ignition, within BAND rows of the axis, with probability >= 0.5."""
    band = p[IGNITION_ROW - BAND: IGNITION_ROW + BAND + 1, IGNITION_COL + 1:]
    hit = np.nonzero((band >= THRESHOLD).any(axis=0))[0]
    return int(hit.max()) + 1 if hit.size else 0


def speed_from_fronts(steps: list[int], fronts: list[int]) -> float | None:
    """Least-squares cells per step over the last four horizons before the edge.

    0.0: the point stalled (last front under STALLED_FRONT). None: fewer than three horizons remain
    before the edge, so the run must be repeated with half the length.
    """
    if fronts[-1] < STALLED_FRONT:
        return 0.0
    kept = [(s, f) for s, f in zip(steps, fronts) if f < EDGE_FRONT][-4:]
    if len(kept) < 3:
        return None
    x = np.array([s for s, _ in kept], dtype=float)
    y = np.array([f for _, f in kept], dtype=float)
    return float(np.polyfit(x, y, 1)[0])


def horizon_minutes(v_cells_per_step: float, dt_s: float) -> list[int]:
    """Six whole-minute horizons over a run long enough for the front to travel TRAVEL_CELLS."""
    steps = MAX_RUN_STEPS if v_cells_per_step <= 0 else math.ceil(TRAVEL_CELLS / v_cells_per_step)
    steps = min(max(steps, MIN_STEPS), MAX_RUN_STEPS)
    last = max(6, math.ceil(steps * dt_s / 60.0))
    last = min(last, int(MAX_RUN_STEPS * dt_s // 60))
    return [math.ceil(last * i / 6) for i in range(1, 7)]


def table_axes(v_lo: float, v_hi: float) -> tuple[np.ndarray, np.ndarray]:
    """Bases and k values of a class's table, from its smallest and largest targets (cells/step)."""
    lo = v_lo / (6.0 * math.e**4) / 2.0
    hi = min(0.95, 2.0 * v_hi / 6.0)
    return np.geomspace(lo, hi, 10), np.arange(0.0, 4.0 + 1e-9, 0.5)


@dataclass
class SpeedTable:
    """Measured median-front speed (cells per step) for one burn_steps; NaN where the point stalled."""

    burn_steps: int
    bases: np.ndarray  # ascending
    ks: np.ndarray  # ascending
    speeds: np.ndarray  # shape (len(bases), len(ks))

    def __post_init__(self) -> None:
        # Plain-Python copies: the joint fit calls predict millions of times.
        self._lb = [math.log(float(b)) for b in self.bases]
        self._ks = [float(k) for k in self.ks]
        self._logs = [[math.log(float(v)) if v > 0 else None for v in row] for row in self.speeds]

    def predict(self, base: float, k: float) -> float | None:
        """Bilinear in (log base, k) on log speed; None outside the table or next to a stalled cell."""
        lb, ks = self._lb, self._ks
        x = math.log(base)
        if not (lb[0] - 1e-12 <= x <= lb[-1] + 1e-12 and ks[0] - 1e-12 <= k <= ks[-1] + 1e-12):
            return None
        i = min(max(bisect.bisect_right(lb, x) - 1, 0), len(lb) - 2)
        j = min(max(bisect.bisect_right(ks, k) - 1, 0), len(ks) - 2)
        l00, l01 = self._logs[i][j], self._logs[i][j + 1]
        l10, l11 = self._logs[i + 1][j], self._logs[i + 1][j + 1]
        if l00 is None or l01 is None or l10 is None or l11 is None:
            return None  # a stalled (NaN) or non-positive corner
        u = (x - lb[i]) / (lb[i + 1] - lb[i])
        w = (k - ks[j]) / (ks[j + 1] - ks[j])
        value = (1 - u) * (1 - w) * l00 + u * (1 - w) * l10 + (1 - u) * w * l01 + u * w * l11
        return math.exp(value)


def _cost(predictions: list[float | None], targets: list[float]) -> float:
    total = 0.0
    for p, t in zip(predictions, targets):
        total += STALL_COST if p is None else abs(math.log(p) - math.log(t)) ** FIT_POWER
    return total


def _minimise_log(f, lo: float, hi: float, coarse: int = 41, iterations: int = 60) -> float:
    """Minimise f over [lo, hi]: a coarse scan, then golden-section search around the best point."""
    xs = np.linspace(lo, hi, coarse)
    values = [f(x) for x in xs]
    best = int(np.argmin(values))
    a, b = xs[max(best - 1, 0)], xs[min(best + 1, coarse - 1)]
    ratio = (math.sqrt(5) - 1) / 2
    c, d = b - ratio * (b - a), a + ratio * (b - a)
    fc, fd = f(c), f(d)
    for _ in range(iterations):
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - ratio * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + ratio * (b - a)
            fd = f(d)
    x = (a + b) / 2
    return x if f(x) <= values[best] else float(xs[best])


def _grid(bounds: tuple[float, float], step: float) -> list[float]:
    n = round((bounds[1] - bounds[0]) / step)
    return [round(bounds[0] + i * step, 10) for i in range(n + 1)]


def fit_class(table: SpeedTable, targets: list[tuple[float, float, float]]) -> tuple[float, float, float]:
    """(base, wind coefficient, slope coefficient) fitted together (ADR-0029, Amendment 2).

    targets: (wind m/s, slope in degrees uphill, target cells per step). The coefficients are scanned on
    a grid within WC_RANGE and SC_RANGE; for each pair, the base is minimised in log space.
    """
    winds = [w for w, _, _ in targets]
    tans = [math.tan(math.radians(d)) for _, d, _ in targets]
    goal = [t for _, _, t in targets]
    lo, hi = math.log(table.bases[0]), math.log(table.bases[-1])
    best = (math.inf, 0.0, 0.0, 0.0)
    for wc in _grid(WC_RANGE, WC_STEP):
        for sc in _grid(SC_RANGE, SC_STEP):
            ks = [wc * w + sc * t for w, t in zip(winds, tans)]

            def cost(log_base: float, ks: list[float] = ks) -> float:
                base = math.exp(log_base)
                return _cost([table.predict(base, k) for k in ks], goal)

            log_base = _minimise_log(cost, lo, hi, coarse=21, iterations=30)
            value = cost(log_base)
            if value < best[0]:
                best = (value, math.exp(log_base), wc, sc)
    return best[1], best[2], best[3]


def fit_bounds(wc: float, sc: float) -> list[str]:
    """The fitted coefficients that lie on a bound of their search range; calibration.md flags them."""
    out = []
    for name, value, (low, high) in (("wind_coefficient", wc, WC_RANGE), ("slope_coefficient", sc, SC_RANGE)):
        if abs(value - low) < 1e-9:
            out.append(f"{name} on its lower bound {low:g}")
        elif abs(value - high) < 1e-9:
            out.append(f"{name} on its upper bound {high:g}")
    return out


# ----------------------------------------------------------------------------------------------
# Runner: probe landscapes, engine runs, the stages, the config and the report.

SWEEP_WINDS = (0.0, 2.0, 4.0, 6.0, 9.0, 12.0, 15.0)
SWEEP_SLOPES = (0.0, 10.0, 20.0)
CELL_SIZES = (30.0, 60.0)
MEMBERS = 200
TABLE_SEED, VERIFY_SEED = 42, 7
EXTINCTION_CELLS = 3
EPSG, ORIGIN = 32634, (500000.0, 4600000.0)
MAX_RETRIES = 4
MODEL_VERSION, TIME_BASIS = "0.4-calibrated", "calibrated-0.4"
MAX_IGNITION_PROBABILITY = 0.95


def write_probe_landscape(directory: Path, code: int, slope_deg: float, cell_m: float) -> Path:
    """One fuel class; elevation is a plane rising east by tan(slope) per metre (falling for a negative slope)."""
    import geotiff_subset

    if (directory / "manifest.json").exists():
        return directory
    directory.mkdir(parents=True, exist_ok=True)
    cols = np.arange(PROBE_COLS, dtype=np.float64)
    if slope_deg < 0:
        cols = cols - (PROBE_COLS - 1)  # the east edge at 0 m, so no elevation is negative
    elevation = np.tile(cols * cell_m * math.tan(math.radians(slope_deg)), (PROBE_ROWS, 1)).astype(np.float32)
    rasters = {"elevation.tif": elevation, "fuel.tif": np.full((PROBE_ROWS, PROBE_COLS), code, dtype=np.uint8)}
    for name, array in rasters.items():
        (directory / name).write_bytes(geotiff_subset.geotiff_bytes(array, cell_m, *ORIGIN, EPSG))
    manifest = {"schema_version": 1, "name": directory.name, "crs": f"EPSG:{EPSG}", "cell_size_m": cell_m,
                "rows": PROBE_ROWS, "cols": PROBE_COLS, "sources": ["synthetic"], "checksums": {}}
    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return directory


def probe_request(wind_ms: float, seed: int, v_guess: float, dt_s: float) -> dict:
    minutes = horizon_minutes(v_guess, dt_s)
    return {"schema_version": 2, "ignition": {"row": IGNITION_ROW, "col": IGNITION_COL},
            "wind": {"speed_ms": wind_ms, "toward_deg": 90.0}, "ensemble": {"size": MEMBERS, "seed": seed},
            "max_steps": round(minutes[-1] * 60 / dt_s), "horizons_min": minutes}


def _class_line(code: int, name: str, base: float, burn_steps: int, wc: float, sc: float) -> str:
    return (f"  {code}: {{ name: {name}, base_ignition: {base:.6g}, burn_steps: {burn_steps}, "
            f"wind_coefficient: {wc:.6g}, slope_coefficient: {sc:.6g} }}")


def _config(classes: list[str], comments: list[str]) -> str:
    lines = [*comments,
             "schema_version: 2",
             f'model_version: "{MODEL_VERSION}"',
             f"time_basis: {TIME_BASIS}",
             f"step_s_per_m: {STEP_S_PER_M}",
             "neighborhood: moore8",
             f"max_ignition_probability: {MAX_IGNITION_PROBABILITY}",
             "fuel_moisture_fraction: 1.0",
             "calibrated_domain:",
             f"  wind_speed_ms: {{ min: {DOMAIN_WIND_MS[0]:g}, max: {DOMAIN_WIND_MS[1]:g} }}",
             "  cell_sizes_m: [" + ", ".join(f"{c:g}" for c in CELL_SIZES) + "]",
             "fuel_classes:",
             "  0: { name: non_burnable, base_ignition: 0.0, burn_steps: 0, wind_coefficient: 0.0, slope_coefficient: 0.0 }",
             *classes]
    return "\n".join(lines) + "\n"


def probe_config(code: int, base: float, burn_steps: int, wc: float, sc: float) -> str:
    return _config([_class_line(code, fire_targets.REFERENCES[code].name, base, burn_steps, wc, sc)], [])


def config_yaml(fits: dict[int, tuple[float, float, float]], burn: dict[int, int]) -> str:
    """The calibrated config from (base, wind coefficient, slope coefficient) per class; every class
    names its reference model in a comment."""
    classes = []
    for code in sorted(fits):
        base, wc, sc = fits[code]
        classes.append(f"  # {fire_targets.REFERENCES[code].model}")
        classes.append(_class_line(code, fire_targets.REFERENCES[code].name, base, burn[code], wc, sc))
    comments = [
        "# SPDX-License-Identifier: GPL-3.0-or-later",
        "# Spread model 0.4-calibrated (ADR-0029, section 1 and Amendments 1 and 2). Generated by",
        "# scripts/data/calibrate_spread.py; the method, targets and errors are in docs/model/calibration.md.",
        "# One dry day (moisture scenario D1L1) and the 10 m open wind. Do not edit by hand.",
    ]
    return _config(classes, comments)


# Bump when the measurement changes, so a resumed run never reuses results measured another way.
METHOD_VERSION = "2"
# Fewer counted upslope points than this in a class is named in the limitations.
THIN_SLOPE_POINTS = 6


def _cache_key(*parts: str) -> str:
    return hashlib.sha1("\x00".join(parts).encode("utf-8")).hexdigest()


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _landscape_fingerprint(land: Path) -> str:
    """Hash of every file of a landscape, so a changed raster is never served from the cache."""
    h = hashlib.sha256()
    for f in sorted(p for p in land.rglob("*") if p.is_file()):
        h.update(f.relative_to(land).as_posix().encode("utf-8") + b"\x00" + _file_sha256(f).encode("ascii"))
    return h.hexdigest()


class Prober:
    """Runs the engine on probe landscapes, with a cache so a rerun resumes."""

    def __init__(self, engine: str, device: str, work: Path):
        self.engine, self.device, self.work = engine, device, work
        self.engine_sha256 = _file_sha256(Path(engine))
        (work / "probes").mkdir(parents=True, exist_ok=True)
        (work / "landscapes").mkdir(parents=True, exist_ok=True)

    def landscape(self, code: int, slope_deg: float, cell_m: float) -> Path:
        name = f"c{code}-s{slope_deg:g}-m{cell_m:g}"
        return write_probe_landscape(self.work / "landscapes" / name, code, slope_deg, cell_m)

    def cache_key(self, config: str, request: dict, land: Path, *extra: str) -> str:
        """Identifies a measurement: method, engine build, landscape contents, config, request and device."""
        return _cache_key(METHOD_VERSION, self.engine_sha256, _landscape_fingerprint(land), config,
                          json.dumps(request, sort_keys=True), self.device, *extra)

    def _run(self, config: str, request: dict, land: Path) -> dict:
        key = self.cache_key(config, request, land)
        cached = self.work / "probes" / f"{key}.json"
        if cached.exists():
            return json.loads(cached.read_text(encoding="utf-8"))
        import rasterio

        with tempfile.TemporaryDirectory(dir=self.work) as tmp:
            t = Path(tmp)
            (t / "config.yaml").write_text(config, encoding="utf-8")
            (t / "request.json").write_text(json.dumps(request), encoding="utf-8")
            out = t / "out"
            out.mkdir()
            done = subprocess.run([self.engine, "run", "--config", str(t / "config.yaml"), "--request",
                                   str(t / "request.json"), "--landscape", str(land), "--out", str(out),
                                   "--device", self.device, "--no-verify", "--max-steps", "50000"],
                                  capture_output=True, text=True, check=False)
            if done.returncode != 0:
                raise RuntimeError(f"engine exit {done.returncode}: {done.stderr[-2000:]}")
            fronts = []
            for m in request["horizons_min"]:
                with rasterio.open(out / f"burn_probability_{m}min.tif") as r:
                    fronts.append(median_front(r.read(1)))
            with rasterio.open(out / "burn_probability.tif") as r:
                reach = float(r.read(1)[IGNITION_ROW, IGNITION_COL + EXTINCTION_CELLS])
            manifest = json.loads((out / "run_manifest.json").read_text(encoding="utf-8"))
        result = {"fronts": fronts, "reach": reach, "time_step_s": manifest["time_step_s"]}
        cached.write_text(json.dumps(result), encoding="utf-8")
        return result

    def measure(self, config: str, land: Path, wind_ms: float, seed: int, v_guess: float, cell_m: float) -> dict:
        """Median-front speed in cells per step; lengthens or shortens the run until it can be measured."""
        dt = STEP_S_PER_M * cell_m
        v = max(v_guess, 1e-9)
        for _ in range(MAX_RETRIES + 1):
            request = probe_request(wind_ms, seed, v, dt)
            r = self._run(config, request, land)
            steps = [round(m * 60 / dt) for m in request["horizons_min"]]
            speed = speed_from_fronts(steps, r["fronts"])
            row = {"speed": speed, "fronts": r["fronts"], "steps": steps,
                   "unreached_share": round(1.0 - r["reach"], 4), "time_step_s": r["time_step_s"]}
            print(json.dumps({"probe": land.name, "wind": wind_ms, **row}), file=sys.stderr, flush=True)
            if speed is None:
                v *= 2.0  # the front reached the edge: shorter run
            elif (speed == 0.0 or speed < 1e-9) and steps[-1] < MAX_RUN_STEPS:
                v /= 4.0  # too short to tell a slow fire from a dead one: longer run
            else:
                row["speed"] = max(speed, 0.0)
                return row
        row["speed"] = 0.0 if row["speed"] is None else max(row["speed"], 0.0)
        return row

    def boundary(self, config: str, code_a: int, code_b: int, v_a: float, v_b: float) -> dict:
        """Fire from code_a into code_b at BOUNDARY_WIND_MS on flat 30 m ground (reported, not a pass rule)."""
        land = write_boundary_landscape(self.work / "landscapes" / f"b{code_a}-{code_b}", code_a, code_b, 30.0)
        # Twice the time the targets give: a fire starting from one cell is slower than its target at first.
        steps_needed = 2.0 * (BOUNDARY_OFFSET / max(v_a, 1e-9) + BOUNDARY_TRAVEL / max(v_b, 1e-9))
        request = probe_request(BOUNDARY_WIND_MS, VERIFY_SEED, TRAVEL_CELLS / steps_needed, 6.0)
        key = self.cache_key(config, request, land, "boundary")
        cached = self.work / "probes" / f"{key}.json"
        if not cached.exists():
            import rasterio

            with tempfile.TemporaryDirectory(dir=self.work) as tmp:
                t = Path(tmp)
                (t / "config.yaml").write_text(config, encoding="utf-8")
                (t / "request.json").write_text(json.dumps(request), encoding="utf-8")
                out = t / "out"
                out.mkdir()
                done = subprocess.run([self.engine, "run", "--config", str(t / "config.yaml"), "--request",
                                       str(t / "request.json"), "--landscape", str(land), "--out", str(out),
                                       "--device", self.device, "--no-verify", "--max-steps", "50000"],
                                      capture_output=True, text=True, check=False)
                if done.returncode != 0:
                    raise RuntimeError(f"engine exit {done.returncode}: {done.stderr[-2000:]}")
                fronts = []
                for m in request["horizons_min"]:
                    with rasterio.open(out / f"burn_probability_{m}min.tif") as r:
                        fronts.append(median_front(r.read(1)))
                with rasterio.open(out / "burn_probability.tif") as r:
                    reach = float(r.read(1)[IGNITION_ROW, IGNITION_COL + BOUNDARY_OFFSET + 5])
            cached.write_text(json.dumps({"fronts": fronts, "reach": reach}), encoding="utf-8")
        r = json.loads(cached.read_text(encoding="utf-8"))
        steps = [round(m * 60 / 6.0) for m in request["horizons_min"]]
        return {"from": code_a, "to": code_b, "fronts": r["fronts"], "steps": steps,
                **boundary_summary(steps, r["fronts"], r["reach"])}

    def table(self, code: int, burn_steps: int, bases: np.ndarray, ks: np.ndarray) -> SpeedTable:
        """Speeds on flat 30 m ground; k is set as the wind speed with a wind coefficient of 1."""
        land = self.landscape(code, 0.0, 30.0)
        speeds = np.full((len(bases), len(ks)), math.nan)
        for i, base in enumerate(bases):
            for j, k in enumerate(ks):
                config = probe_config(code, float(base), burn_steps, 1.0, 0.0)
                guess = min(0.9, 6.0 * float(base) * math.exp(float(k)))
                r = self.measure(config, land, float(k), TABLE_SEED, guess, 30.0)
                speeds[i, j] = r["speed"] if r["speed"] > 0 else math.nan
        return SpeedTable(burn_steps, np.asarray(bases), np.asarray(ks), speeds)


def sweep_targets(code: int) -> list[dict]:
    points = []
    for slope in SWEEP_SLOPES:
        for wind in SWEEP_WINDS:
            t = fire_targets.target_m_per_min(code, wind, slope)
            point = {"code": code, "wind_ms": wind, "slope_deg": slope, "target_m_per_min": t,
                     "counted": counted(wind, t)}
            if not point["counted"]:
                point["why_not"] = "above the 240 m/min cutoff" if t > CUTOFF_M_PER_MIN else "outside 2 to 12 m/s"
            if code == 1:
                point["gr2_m_per_min"] = fire_targets.cross_check_gr2(wind, slope)
            points.append(point)
    return points


def _near_edge(table: SpeedTable, base: float, k_max: float) -> str | None:
    """Which edge of the table the fit touches, if any; k_max is the largest k the fit uses."""
    if base <= table.bases[1]:
        return "low base"
    if base >= table.bases[-2] and table.bases[-1] < MAX_IGNITION_PROBABILITY:
        return "high base"
    if k_max >= table.ks[-2]:
        return "high k"
    return None


def _extend(table_axes_: tuple[np.ndarray, np.ndarray], edge: str) -> tuple[np.ndarray, np.ndarray]:
    bases, ks = table_axes_
    if edge == "low base":
        bases = np.geomspace(bases[0] / 4.0, bases[-1], len(bases))
    elif edge == "high base":
        bases = np.geomspace(bases[0], min(bases[-1] * 4.0, MAX_IGNITION_PROBABILITY), len(bases))
    else:
        ks = np.arange(0.0, ks[-1] + 1.0 + 1e-9, 0.5)
    return bases, ks


def _k_max(wc: float, sc: float, targets: list[tuple[float, float, float]]) -> float:
    return max(wc * w + sc * math.tan(math.radians(d)) for w, d, _ in targets)


def calibrate_class(prober: Prober, code: int, points: list[dict], log: dict) -> dict | None:
    """Choose burn_steps on the ladder; at each, fit base, wind and slope coefficient together on every
    counted point and check them with the engine on the 30 m grid (ADR-0029, Amendments 1 and 2)."""
    flat = [p for p in points if p["counted"] and p["slope_deg"] == 0.0]
    allc = [p for p in points if p["counted"]]
    v_lo = cells_per_step(min(p["target_m_per_min"] for p in allc))
    v_hi = cells_per_step(max(p["target_m_per_min"] for p in allc))
    floor = burn_steps_floor(min(p["target_m_per_min"] for p in flat))
    entry = {"floor": floor, "tried": []}
    log[code] = entry
    targets = [(p["wind_ms"], p["slope_deg"], cells_per_step(p["target_m_per_min"])) for p in allc]
    for burn_steps in ladder(floor):
        axes = table_axes(v_lo, v_hi)
        table = prober.table(code, burn_steps, *axes)
        base, wc, sc = fit_class(table, targets)
        edge = _near_edge(table, base, _k_max(wc, sc, targets))
        if edge:
            axes = _extend(axes, edge)
            table = prober.table(code, burn_steps, *axes)
            base, wc, sc = fit_class(table, targets)
            if _near_edge(table, base, _k_max(wc, sc, targets)):
                entry["tried"].append({"burn_steps": burn_steps, "result": f"fit on the table edge ({edge})"})
                continue
        config = probe_config(code, base, burn_steps, wc, sc)
        errors = []
        for p in allc:
            target = cells_per_step(p["target_m_per_min"])
            land = prober.landscape(code, p["slope_deg"], 30.0)
            r = prober.measure(config, land, p["wind_ms"], VERIFY_SEED, target, 30.0)
            errors.append({"wind_ms": p["wind_ms"], "slope_deg": p["slope_deg"],
                           "error": round(relative_error(r["speed"], target), 4)})
        tried = {"burn_steps": burn_steps, "base": base, "wc": wc, "sc": sc, "errors": errors,
                 "passes": passes([e["error"] for e in errors])}
        entry["tried"].append(tried)
        if tried["passes"]:
            return {"burn_steps": burn_steps, "base": base, "wc": wc, "sc": sc, "table": table}
    return None


DOWNHILL_SLOPES = (-10.0, -20.0)
DOWNHILL_WINDS = (2.0, 6.0, 12.0)


def downhill(prober: Prober, config: str, codes: list[int], rows: list[dict]) -> list[dict]:
    """Speeds down 10° and 20° slopes, with the wind, on the 30 m grid (Amendment 2; reported, not counted)."""
    out = []
    for code in codes:
        for wind in DOWNHILL_WINDS:
            flat = next((r["model_m_per_min"] for r in rows if r["code"] == code and r["cell_m"] == 30.0
                         and r["wind_ms"] == wind and r["slope_deg"] == 0.0), None)
            for slope in DOWNHILL_SLOPES:
                guess = max(cells_per_step(flat or 0.0) / 2.0, 1e-4)
                r = prober.measure(config, prober.landscape(code, slope, 30.0), wind, VERIFY_SEED, guess, 30.0)
                out.append({"code": code, "wind_ms": wind, "slope_deg": slope,
                            "model_m_per_min": round(r["speed"] * 60.0 / STEP_S_PER_M, 4),
                            "flat_m_per_min": flat, "unreached_share": r["unreached_share"]})
    return out


BOUNDARY_PAIRS = ((1, 3), (3, 1), (1, 2), (2, 3))  # grass to forest, forest to grass, grass to shrub, shrub to forest
BOUNDARY_OFFSET = 10  # the boundary lies this many cells east of the ignition
BOUNDARY_WIND_MS = 6.0
BOUNDARY_TRAVEL = 30  # cells of the second fuel the run is long enough to cross


def write_boundary_landscape(directory: Path, code_a: int, code_b: int, cell_m: float) -> Path:
    """Flat; fuel code_a up to BOUNDARY_OFFSET cells east of the ignition, code_b beyond."""
    import geotiff_subset

    if (directory / "manifest.json").exists():
        return directory
    directory.mkdir(parents=True, exist_ok=True)
    fuel = np.full((PROBE_ROWS, PROBE_COLS), code_a, dtype=np.uint8)
    fuel[:, IGNITION_COL + BOUNDARY_OFFSET + 1:] = code_b
    rasters = {"elevation.tif": np.zeros((PROBE_ROWS, PROBE_COLS), dtype=np.float32), "fuel.tif": fuel}
    for name, array in rasters.items():
        (directory / name).write_bytes(geotiff_subset.geotiff_bytes(array, cell_m, *ORIGIN, EPSG))
    manifest = {"schema_version": 1, "name": directory.name, "crs": f"EPSG:{EPSG}", "cell_size_m": cell_m,
                "rows": PROBE_ROWS, "cols": PROBE_COLS, "sources": ["synthetic"], "checksums": {}}
    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return directory


def boundary_summary(steps: list[int], fronts: list[int], reach_beyond: float) -> dict:
    """Share of members that crossed (reached 5 cells past the boundary) and the median-front speed past it."""
    beyond = [(s, f) for s, f in zip(steps, fronts) if BOUNDARY_OFFSET + 5 <= f < EDGE_FRONT]
    speed = None
    if len(beyond) >= 2:
        speed = float(np.polyfit([s for s, _ in beyond], [f for _, f in beyond], 1)[0])
    return {"crossing_share": round(reach_beyond, 4), "speed_after_cells_per_step": speed}


def steep_share(landscape: Path) -> dict:
    import rasterio

    with rasterio.open(landscape / "elevation.tif") as r:
        z = r.read(1).astype(np.float64)
        cell = abs(r.transform.a)
    with rasterio.open(landscape / "fuel.tif") as r:
        fuel = r.read(1)
    gy, gx = np.gradient(z, cell)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    burnable = np.isin(fuel, [1, 2, 3, 4])
    share = float((slope[burnable] > 20.0).mean()) if burnable.any() else 0.0
    return {"landscape": landscape.name, "burnable_cells": int(burnable.sum()), "steeper_than_20_deg": round(share, 4)}


def verify_all(prober: Prober, config: str, points: dict[int, list[dict]]) -> list[dict]:
    rows = []
    for code, plist in points.items():
        for cell in CELL_SIZES:
            for p in plist:
                land = prober.landscape(code, p["slope_deg"], cell)
                target = cells_per_step(p["target_m_per_min"])
                r = prober.measure(config, land, p["wind_ms"], VERIFY_SEED, max(target, 1e-4), cell)
                model = r["speed"] * 60.0 / STEP_S_PER_M
                rows.append({**p, "cell_m": cell, "model_m_per_min": round(model, 4),
                             "error": round(relative_error(model, p["target_m_per_min"]), 4),
                             "unreached_share": r["unreached_share"], "fronts": r["fronts"], "steps": r["steps"]})
    return rows


def class_verdicts(rows: list[dict]) -> dict[int, dict]:
    out = {}
    for code in sorted({r["code"] for r in rows}):
        verdict = {}
        for cell in CELL_SIZES:
            errs = [r["error"] for r in rows if r["code"] == code and r["cell_m"] == cell and r["counted"]]
            verdict[f"{cell:g}"] = {"median_error": round(float(np.median(errs)), 4) if errs else None,
                                    "max_error": round(max(errs), 4) if errs else None,
                                    "points": len(errs), "passes": passes(errs)}
        verdict["passes"] = all(v["passes"] for v in verdict.values())
        out[code] = verdict
    return out


def _pct(x: float | None) -> str:
    return "–" if x is None else f"{100 * x:.0f} %"


def report_markdown(results: dict) -> str:
    """docs/model/calibration.md, from calibration-results.json."""
    failed = [c for c, v in results["verdicts"].items() if not v["passes"]] + results.get("unfitted", [])
    lines = ["# Calibration of the spread model (model 0.4-calibrated)", ""]
    if results.get("quick"):
        lines += ["> **Quick run, not a calibration.** A reduced sweep for testing the script.", ""]
    lines += [
        "Generated by `scripts/data/calibrate_spread.py` (ADR-0029, section 1 and Amendments 1 and 2). Do not edit",
        "by hand: rerun the script. The data is in `calibration-results.json`.",
        "",
        "## Result",
        "",
    ]
    if failed:
        names = ", ".join(fire_targets.REFERENCES[int(c)].name for c in sorted({int(c) for c in failed}))
        lines += [f"**FAILED** for {names}. Under ADR-0029 A1 stops here and the maintainer decides. No config",
                  "was written.", ""]
    else:
        grids = sorted({f"{r['cell_m']:g} m" for r in results["points"]}, key=lambda g: float(g.split()[0]))
        if results.get("partial"):
            names = ", ".join(fire_targets.REFERENCES[int(c)].name for c in sorted(int(c) for c in results["fits"]))
            lines += [f"Every calibrated class passes the bound on every grid run ({' and '.join(grids)}). This run",
                      f"calibrated only {names}, so no config was written.", ""]
        else:
            lines += [f"Every class passes the bound on every grid run ({' and '.join(grids)}). The config is",
                      "`config/spread_model.yaml`.", ""]
    header = ("| Class | Reference model | `burn_steps` | `base_ignition` | `wind_coefficient` | `slope_coefficient` "
              "| 30 m median / max | 60 m median / max | Pass |")
    lines += [header, "|---|---|---|---|---|---|---|---|---|"]
    for code, fit in sorted(results["fits"].items(), key=lambda kv: int(kv[0])):
        v = results["verdicts"].get(code) or results["verdicts"].get(int(code))
        ref = fire_targets.REFERENCES[int(code)]
        if v is None:
            lines.append(f"| {ref.name} | {ref.model} | – | – | – | – | – | – | no fit |")
            continue
        grids = []
        for cell in ("30", "60"):
            g = v.get(cell)
            grids.append("not run" if g is None else f"{_pct(g['median_error'])} / {_pct(g['max_error'])}")
        lines.append(f"| {ref.name} | {ref.model} | {fit['burn_steps']} ({fit['burn_steps'] // fit['floor']} × "
                     f"floor {fit['floor']}) | {fit['base']:.6g} | {fit['wc']:.6g} | {fit['sc']:.6g} | {grids[0]} | "
                     f"{grids[1]} | {'yes' if v['passes'] else 'no'} |")
    for code in results.get("unfitted", []):
        ref = fire_targets.REFERENCES[int(code)]
        lines.append(f"| {ref.name} | {ref.model} | no `burn_steps` on the ladder passed | – | – | – | – | – | no |")
    flagged = [(int(code), fit.get("on_bound", [])) for code, fit in results["fits"].items() if fit.get("on_bound")]
    lines.append("")
    if flagged:
        lines += ["**On a bound of the search range** (ADR-0029, Amendment 2):", ""]
        for code, flags in sorted(flagged):
            lines.append(f"- {fire_targets.REFERENCES[code].name}: {', '.join(flags)}.")
        lines.append("")
    lines += [
        "## Method",
        "",
        "- **Targets:** `scripts/data/fire_targets.py`, moisture scenario D1L1 (dead 3, 4 and 5 %, live",
        "  herbaceous 30 %, live woody 60 %), 10 m open wind blowing straight upslope.",
        "  - Grass: Cheney et al. (1998), natural pasture, fully cured, with McArthur's rule that the rate",
        "    doubles every 10° upslope (Noble et al. 1980). For Cheney's model this rule is an extrapolation.",
        "  - Shrub, forest and cropland: Rothermel (1972) as the BehavePlus engine computes it (firelab/behave),",
        "    with Scott and Burgan's (2005) SH2, TU1 and GR1. Wind: 10 m ÷ 1.15 = 20 ft wind, times Andrews'",
        "    (2012) wind adjustment factor: unsheltered for SH2 and GR1, sheltered for TU1 under a reference",
        "    stand of 15 m, cover 50 %, crown ratio 0.4. No wind limit (BehavePlus default).",
        "  - Which of TU1 and TL3 is closer to Bulgarian stands has not been measured; TU1 is the faster.",
        "- **Statistic:** the median head-fire front, the farthest cell within 3 rows of the wind axis with",
        "  burn probability at least 0.5, on a 61 × 161 probe grid of one class. Its speed is the least-squares",
        "  slope over the last four of six horizons before the edge. 200 members.",
        "- **Not reached:** the share of members whose fire never burned the cell 3 cells downwind of the",
        "  ignition (90 m on the 30 m grid, 180 m on the 60 m grid). It is not a member extinction fraction:",
        "  the engine reports no per-member extinction, a fire can pass beside that cell, and a fire that",
        "  burned it can still die later. It shows how often a fire fails to get going.",
        "- **Fit:** for each `burn_steps` on the ladder (1, 2, 4, 8, 16 times the floor, the time the front",
        "  takes to cross a cell at the slowest counted flat target), a table of speeds over `base_ignition`",
        "  and `k = wind_coefficient × V + slope_coefficient × tan(slope)` is measured with the engine (seed",
        "  42). `base_ignition`, `wind_coefficient` and `slope_coefficient` are fitted together to every",
        "  counted point of the class, flat and slope (ADR-0029, Amendment 2): the coefficients on a grid (wind",
        "  0 to 0.40 in steps of 0.01, slope 0 to 8 in steps of 0.1), the base by a scan and golden-section",
        "  search in log space. The fit is checked with the engine on every counted point on the 30 m grid",
        "  (seed 7), and the smallest `burn_steps` that passes is kept.",
        "- **Objective:** the sum of the eighth powers of the log errors, which comes close to minimising the",
        "  worst point. It replaced least squares after a least-squares fit, on the speed tables of the run of",
        "  10 December, was predicted to miss the bound for cropland by 3 points. The engine check alone decides.",
        "- **Pass:** over counted points, median absolute relative error ≤ 25 % and none above 50 %, on the",
        "  30 m and the 60 m grid, from engine runs with the final values (seed 7). Counted: 10 m wind of 2",
        "  to 12 m/s and a target of at most 240 m/min (the cutoff of 0.8 cells per step).",
        "- **CPU and CUDA:** `Cuda.CalibratedConfigMatchesCpu` (`sim/tests/gpu/test_cuda_engine.cpp`) checks",
        "  that both engines agree within 0.01 with this config.",
        "",
        "## Every point",
        "",
        "Speeds in m/min. Error is |model − target| / target. A stalled point has model speed 0.",
        "",
        "| Class | Grid | Wind m/s | Slope ° | Target | Model | Error | Counted | Not reached 3 cells | GR2 check |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results["points"]:
        ref = fire_targets.REFERENCES[int(r["code"])]
        gr2 = f"{r['gr2_m_per_min']:.2f}" if "gr2_m_per_min" in r else ""
        why = "yes" if r["counted"] else f"no: {r['why_not']}"
        lines.append(f"| {ref.name} | {r['cell_m']:g} m | {r['wind_ms']:g} | {r['slope_deg']:g} | "
                     f"{r['target_m_per_min']:.2f} | {r['model_m_per_min']:.2f} | {_pct(r['error'])} | {why} | "
                     f"{_pct(r['unreached_share'])} | {gr2} |")
    lines += ["", "## Fuel boundaries (reported, not a pass rule)", "",
              f"Flat 30 m ground, wind {BOUNDARY_WIND_MS:g} m/s toward the boundary, which lies {BOUNDARY_OFFSET} cells",
              "downwind of the ignition. Crossed: the share of members whose fire reached 5 cells past the",
              "boundary. The burn window belongs to the source cell and the ignition probability to the target,",
              "so a short-lived source may fail to light a fuel with a small probability (ADR-0029, Amendment 1).",
              "", "| From | To | Crossed | Speed after the boundary | Same fuel, uniform |", "|---|---|---|---|---|"]
    for b in results.get("boundaries", []):
        farthest = max(b.get("fronts") or [0])
        if b["speed_after_m_per_min"] is not None:
            after = f"{b['speed_after_m_per_min']:.2f}"
        elif farthest >= EDGE_FRONT:  # crossed, and reached the far edge between two samples
            after = "crossed, too fast to time between samples"
        elif farthest >= BOUNDARY_OFFSET + 5:
            after = "crossed, too few samples to time"
        else:
            after = "median front did not cross"
        uniform = "–" if b.get("uniform_m_per_min") is None else f"{b['uniform_m_per_min']:.2f}"
        lines.append(f"| {fire_targets.REFERENCES[int(b['from'])].name} | {fire_targets.REFERENCES[int(b['to'])].name} | "
                     f"{_pct(b['crossing_share'])} | {after} | {uniform} |")
    if results.get("downhill"):
        lines += ["", "## Downhill (reported, not counted)", "",
                  "Every sweep point is a fire running uphill with the wind. These are the model's speeds down 10° and",
                  "20° slopes, with the wind blowing downhill, on the 30 m grid, beside its flat speed at the same",
                  "wind. No target is fitted to them: downhill spread is not calibrated (ADR-0029, Amendment 2).",
                  "", "| Class | Wind m/s | Slope ° | Downhill | Flat | Ratio | Not reached 3 cells |",
                  "|---|---|---|---|---|---|---|"]
        for d in results["downhill"]:
            flat = d.get("flat_m_per_min")
            ratio = f"{d['model_m_per_min'] / flat:.2f}" if flat else "–"
            flat_text = f"{flat:.2f}" if flat is not None else "–"
            lines.append(f"| {fire_targets.REFERENCES[int(d['code'])].name} | {d['wind_ms']:g} | {d['slope_deg']:g} | "
                         f"{d['model_m_per_min']:.2f} | {flat_text} | {ratio} | {_pct(d['unreached_share'])} |")
    lines += ["", "## Steep ground in the landscapes", "",
              "Slope is not flagged per run (ADR-0029, item 4). The sweep covers 0 to 20°; this is the share of",
              "burnable cells steeper than that.", "", "| Landscape | Burnable cells | Steeper than 20° |", "|---|---|---|"]
    for s in results["steep"]:
        lines.append(f"| {s['landscape']} | {s['burnable_cells']} | {_pct(s['steeper_than_20_deg'])} |")
    lines += ["", "## Limitations", "",
              "- The speeds hold for uniform fuel, uniform slope and a steady wind, the conditions of the probes.",
              "  Mixed fuel is only looked at across the boundaries above; a turning wind is not checked here.",
              "- The forest target uses a fixed reference stand (15 m, cover 50 %, crown ratio 0.4) to turn the",
              "  10 m wind into a mid-flame wind. Under an open stand the real mid-flame wind is stronger, so the",
              "  target, and the model fitted to it, under-predict forest spread there.",
              *_thin_slope_lines(results["points"]),
              "- One dry day (D1L1) only. Other moisture is not represented.",
              "- Surface fire only. Crown fire is not modelled, so large forest fires are under-predicted.",
              "- Spread above 240 m/min (grass running upslope in strong wind) is above the cutoff and under-predicted.",
              "- `burn_steps` is the time the front needs to cross a cell, not the time the fuel flames.",
              "- Downhill spread is not calibrated. A class's slope coefficient also slows its spread downhill.",
              "- The speeds match published models; they are not an uncertainty on a real fire's arrival time.",
              ""]
    return "\n".join(lines)


def _thin_slope_lines(points: list[dict]) -> list[str]:
    """A limitation for each class whose slope fit rests on few upslope points (most are above the cutoff)."""
    lines = []
    for code in sorted({int(p["code"]) for p in points}):
        up = sorted((p["slope_deg"], p["wind_ms"]) for p in points if int(p["code"]) == code and p["counted"]
                    and p["cell_m"] == 30.0 and p["slope_deg"] > 0)
        if len(up) < THIN_SLOPE_POINTS:
            where = ", ".join(f"{s:g}° at {w:g} m/s" for s, w in up) or "none"
            lines += [f"- The {fire_targets.REFERENCES[code].name} slope coefficient rests on {len(up)} counted upslope "
                      f"points on the 30 m grid: {where}.",
                      "  The other upslope points are not counted (see the table of points)."]
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--engine", required=True)
    ap.add_argument("--device", default="cuda", choices=["cpu", "cuda"])
    ap.add_argument("--work", required=True)
    ap.add_argument("--landscape", action="append", default=[])
    ap.add_argument("--classes", default="1,2,3,4")
    ap.add_argument("--out-config", default="config/spread_model.yaml")
    ap.add_argument("--out-doc", default="docs/model/calibration.md")
    ap.add_argument("--out-json", default="docs/model/calibration-results.json")
    ap.add_argument("--quick", action="store_true", help="reduced sweep for testing the script")
    a = ap.parse_args(argv)
    if a.quick:
        global SWEEP_WINDS, SWEEP_SLOPES, CELL_SIZES, LADDER_FACTORS, MEMBERS
        SWEEP_WINDS, SWEEP_SLOPES, CELL_SIZES, LADDER_FACTORS, MEMBERS = (2.0, 12.0), (0.0, 10.0), (30.0,), (8,), 50
    prober = Prober(str(Path(a.engine).resolve()), a.device, Path(a.work).resolve())
    codes = [int(c) for c in a.classes.split(",")]
    points = {code: sweep_targets(code) for code in codes}
    log: dict = {}
    fitted = {}
    for code in codes:
        fit = calibrate_class(prober, code, points[code], log)
        if fit is not None:
            fitted[code] = fit
    unfitted = [c for c in codes if c not in fitted]
    burn = {c: f["burn_steps"] for c, f in fitted.items()}
    config = config_yaml({c: (f["base"], f["wc"], f["sc"]) for c, f in fitted.items()}, burn)
    rows = verify_all(prober, config, {c: points[c] for c in fitted})
    verdicts = class_verdicts(rows)
    downhill_rows = downhill(prober, config, sorted(fitted), rows)
    boundaries = []
    for code_a, code_b in BOUNDARY_PAIRS:
        if code_a in fitted and code_b in fitted:
            v_a = cells_per_step(fire_targets.target_m_per_min(code_a, BOUNDARY_WIND_MS, 0.0))
            v_b = cells_per_step(fire_targets.target_m_per_min(code_b, BOUNDARY_WIND_MS, 0.0))
            row = prober.boundary(config, code_a, code_b, v_a, v_b)
            uniform = [r["model_m_per_min"] for r in rows if r["code"] == code_b and r["cell_m"] == 30.0
                       and r["wind_ms"] == BOUNDARY_WIND_MS and r["slope_deg"] == 0.0]
            row["uniform_m_per_min"] = uniform[0] if uniform else None
            sp = row.pop("speed_after_cells_per_step")
            row["speed_after_m_per_min"] = None if sp is None else round(sp * 60.0 / STEP_S_PER_M, 4)
            boundaries.append(row)
    # A config without every class would make landscapes holding the others fail to load
    # (sim/src/landscape.cpp), so only a run over all classes writes one.
    partial = sorted(codes) != sorted(fire_targets.REFERENCES)
    results = {
        "quick": a.quick, "partial": partial, "members": MEMBERS, "seeds": {"table": TABLE_SEED, "verify": VERIFY_SEED},
        "objective": f"sum of |log error|^{FIT_POWER}", "unfitted": unfitted, "ladder_log": log,
        "fits": {c: {"burn_steps": f["burn_steps"], "floor": log[c]["floor"], "base": f["base"], "wc": f["wc"],
                     "sc": f["sc"], "on_bound": fit_bounds(f["wc"], f["sc"]),
                     "table": {"bases": [float(b) for b in f["table"].bases], "ks": [float(k) for k in f["table"].ks]}}
                 for c, f in fitted.items()},
        "verdicts": verdicts, "points": rows, "boundaries": boundaries, "downhill": downhill_rows,
        "steep": [steep_share(Path(p)) for p in a.landscape],
    }
    ok = not unfitted and all(v["passes"] for v in verdicts.values())
    Path(a.out_json).write_text(json.dumps(results, indent=1, default=str) + "\n", encoding="utf-8", newline="\n")
    Path(a.out_doc).write_text(report_markdown(results), encoding="utf-8", newline="\n")
    if ok and not a.quick and not partial:
        Path(a.out_config).write_text(config, encoding="utf-8", newline="\n")
    return 0 if ok else 3


if __name__ == "__main__":
    sys.exit(main())
