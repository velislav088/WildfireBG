# SPDX-License-Identifier: GPL-3.0-or-later
"""Calibrate the spread model to published spread rates (ADR-0029, section 1 and Amendment 1).

Fits, per fuel class, `base_ignition`, `wind_coefficient` and `burn_steps`, then one
`slope_coefficient`, so that the model's median head-fire speed matches `fire_targets.py`.

On uniform ground with the wind blowing straight upslope, the ignition probability toward a
neighbour at angle theta from the wind is min(base * exp(cos(theta) * k), 0.95), with
k = wind_coefficient * V + slope_coefficient * tan(slope). So the speed depends only on
(burn_steps, base, k). The runner measures a table of it with the engine. The fit interpolates in
the table, and engine runs with the fitted values decide pass or fail.

Needs numpy, PyYAML and, for the runner, rasterio.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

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

STALL_COST = math.log(1e-6) ** 2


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

    def predict(self, base: float, k: float) -> float | None:
        """Bilinear in (log base, k) on log speed; None outside the table or next to a stalled cell."""
        lb = np.log(self.bases)
        x = math.log(base)
        if not (lb[0] - 1e-12 <= x <= lb[-1] + 1e-12 and self.ks[0] - 1e-12 <= k <= self.ks[-1] + 1e-12):
            return None
        i = min(max(int(np.searchsorted(lb, x, side="right")) - 1, 0), len(lb) - 2)
        j = min(max(int(np.searchsorted(self.ks, k, side="right")) - 1, 0), len(self.ks) - 2)
        corners = self.speeds[i:i + 2, j:j + 2]
        if np.isnan(corners).any() or (corners <= 0).any():
            return None
        u = (x - lb[i]) / (lb[i + 1] - lb[i])
        w = (k - self.ks[j]) / (self.ks[j + 1] - self.ks[j])
        logs = np.log(corners)
        value = ((1 - u) * (1 - w) * logs[0, 0] + u * (1 - w) * logs[1, 0]
                 + (1 - u) * w * logs[0, 1] + u * w * logs[1, 1])
        return float(math.exp(value))


def _cost(predictions: list[float | None], targets: list[float]) -> float:
    total = 0.0
    for p, t in zip(predictions, targets):
        total += STALL_COST if p is None else (math.log(p) - math.log(t)) ** 2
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


def fit_class(table: SpeedTable, targets: list[tuple[float, float]]) -> tuple[float, float]:
    """(base, wind coefficient) that best match (wind m/s, target cells per step) on flat ground."""
    winds = [w for w, _ in targets]
    goal = [t for _, t in targets]
    lo, hi = math.log(table.bases[0]), math.log(table.bases[-1])
    best = (math.inf, 0.0, 0.0)
    for wc in np.arange(0.0, 0.40 + 1e-9, 0.005):

        def cost(log_base: float, wc: float = float(wc)) -> float:
            return _cost([table.predict(math.exp(log_base), wc * w) for w in winds], goal)

        log_base = _minimise_log(cost, lo, hi)
        value = cost(log_base)
        if value < best[0]:
            best = (value, math.exp(log_base), float(wc))
    return best[1], best[2]


def fit_slope(tables: dict[int, SpeedTable], fits: dict[int, tuple[float, float]],
              slope_targets: list[tuple[int, float, float, float]]) -> float:
    """One slope coefficient in [0, 5] for all classes, from (class, wind, slope deg, target cells/step)."""

    def cost(sc: float) -> float:
        predictions = []
        for code, wind, deg, _ in slope_targets:
            base, wc = fits[code]
            predictions.append(tables[code].predict(base, wc * wind + sc * math.tan(math.radians(deg))))
        return _cost(predictions, [t for *_, t in slope_targets])

    coarse = min(np.arange(0.0, 5.0 + 1e-9, 0.05), key=cost)
    fine = np.arange(max(coarse - 0.05, 0.0), min(coarse + 0.05, 5.0) + 1e-9, 0.01)
    return round(float(min(fine, key=cost)), 2)
