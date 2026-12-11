# SPDX-License-Identifier: GPL-3.0-or-later
"""Real time per step (ADR-0029): limits, conversions and the time fields of a manifest.

The engine and its rasters stay in steps. A run's step lasts ``time_step_s`` seconds, which the
API computes from the engine config exactly as the engine does, so the two always agree.
"""

import math
from dataclasses import dataclass
from pathlib import Path

import yaml

# The longest run in simulated minutes (ADR-0029 item 13). It may drop to 360 after the GPU
# measurement of A1; this constant is the only place to change.
MAX_HORIZON_MIN = 720
# Runs longer than this many steps need request schema 2 and a GPU worker (ADR-0029 item 13).
CPU_MAX_STEPS = 1000
# The engine's schema maximum of max_steps for request schema 2.
ENGINE_MAX_STEPS = 50000
# The engine accepts 1 to this many horizons.
MAX_HORIZONS = 6
# A run whose manifest has no model_version predates ADR-0029 and keeps ADR-0023's scale.
LEGACY_TIME_STEP_S = 12
LEGACY_TIME_BASIS = "approximate-grass-12s"
# The engine accepts a horizon equal to the run's length despite rounding, with this margin.
RELATIVE_MARGIN = 1e-9


def _positive_number(value: object) -> bool:
    """A finite number above 0. Not a bool, and not an integer too large for a float."""
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value) and value > 0  # type: ignore[arg-type, operator]
    except OverflowError:
        return False


@dataclass(frozen=True)
class TimeBasis:
    """The step length that one engine config gives (``docs/engine-interface.md``)."""

    schema_version: int
    time_step_s: float | None
    step_s_per_m: float | None

    def step_s(self, cell_size_m: float) -> float:
        """Seconds per step on a grid of this cell size, the manifest's ``time_step_s``."""
        if self.schema_version == 1:
            return self.time_step_s  # type: ignore[return-value]
        return self.step_s_per_m * cell_size_m  # type: ignore[operator]


def read_time_basis(config: Path) -> TimeBasis:
    """Read the step length from the spread-model config, or raise ``ValueError``.

    Schema 1 has a fixed ``time_step_s``; schema 2 has ``step_s_per_m``. Only the file name goes
    into the message: deployment paths stay out of logs.
    """
    return time_basis_from(
        yaml.safe_load(Path(config).read_text(encoding="utf-8")), Path(config).name
    )


def time_basis_from(data: object, name: str) -> TimeBasis:
    """The step length of a parsed config; ``name`` is the file name for the message."""
    if not isinstance(data, dict):
        raise ValueError(f"time basis missing in {name}")
    schema = data.get("schema_version")
    if type(schema) is int and schema == 1 and _positive_number(data.get("time_step_s")):
        return TimeBasis(1, float(data["time_step_s"]), None)
    if type(schema) is int and schema == 2 and _positive_number(data.get("step_s_per_m")):
        return TimeBasis(2, None, float(data["step_s_per_m"]))
    raise ValueError(f"time basis missing in {name}")


def steps_for_minutes(minutes: int, time_step_s: float) -> int:
    """Exactly ``ceil(minutes × 60 / time_step_s)`` (ADR-0029 item 10)."""
    return math.ceil(minutes * 60 / time_step_s)


def max_run_steps(time_step_s: float) -> int:
    """The step cap of a run: ``MAX_HORIZON_MIN`` of simulated time, at most the engine's
    schema maximum."""
    return min(steps_for_minutes(MAX_HORIZON_MIN, time_step_s), ENGINE_MAX_STEPS)


def within_run(minutes: int, steps: int, time_step_s: float) -> bool:
    """True when a horizon of ``minutes`` lies within ``steps`` steps, by the engine's rule."""
    return minutes * 60 <= steps * time_step_s * (1 + RELATIVE_MARGIN)


def horizon_file(minutes: int) -> str:
    """The engine's file name for one horizon."""
    return f"burn_probability_{minutes}min.tif"


def manifest_time(manifest: object) -> dict:
    """The time fields to serve for a stored run manifest (ADR-0029 item 11).

    No ``model_version``: the run predates the ADR and is served with ADR-0023's 12 s scale, which
    the engine always marks as outside the calibrated domain. A ``model_version`` without a valid
    ``time_step_s``: no time fields at all. Otherwise each valid field as the engine wrote it.
    Nothing is guessed.
    """
    if not isinstance(manifest, dict):
        return {}
    if "model_version" not in manifest:
        return {
            "time_step_s": LEGACY_TIME_STEP_S,
            "time_basis": LEGACY_TIME_BASIS,
            "outside_calibrated_domain": True,
        }
    step = manifest.get("time_step_s")
    if not _positive_number(step):
        return {}
    fields: dict = {"time_step_s": step}
    basis = manifest.get("time_basis")
    if isinstance(basis, str) and basis:
        fields["time_basis"] = basis
    outside = manifest.get("outside_calibrated_domain")
    if isinstance(outside, bool):
        fields["outside_calibrated_domain"] = outside
    return fields
