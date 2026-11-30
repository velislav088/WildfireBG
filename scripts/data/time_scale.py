# SPDX-License-Identifier: GPL-3.0-or-later
"""What one simulation step could mean in seconds (T-060, ADR-0023). Standard library only.

    python scripts/data/time_scale.py [--results docs/model/plausibility-results.json]

Reads the result of the plausibility check (scripts/data/plausibility.py, T-040), which compared
the model's grass spread with Cheney, Gould and Catchpole (1998), and prints every number that
ADR-0023 quotes:

1. the step duration each published grass rate implies, at wind of 3 m/s and more (the calm row
   is reported apart: the model spreads in calm air and the published model hardly does);
2. the one scale taken from them, the median, rounded to whole seconds;
3. what that scale makes of the step counts in the app, and of the Kresna demo run;
4. what it would imply for shrub and forest, whose published rates were not found. Those lines
   are the model's own speeds expressed in km/h, not evidence that they are right.

It changes nothing and writes nothing.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

DEFAULT_RESULTS = Path(__file__).resolve().parents[2] / "docs/model/plausibility-results.json"
APP_STEP_COUNTS = (100, 400, 1000)  # the three simulation lengths of the web app (T-048)
KRESNA_REAL_FIRE_DAYS = (5, 6)  # docs/model/validation.md: "the five to six days the real fire lasted"


def implied_durations(rows: list[dict]) -> tuple[list[float], float | None]:
    """Step durations (s) implied by grass at wind of 3 m/s and more, and the calm one."""
    grass = [r for r in rows if r["fuel"] == "grass" and r.get("implied_step_s") is not None]
    windy = [r["implied_step_s"] for r in grass if r["wind_ms"] >= 3]
    calm = next((r["implied_step_s"] for r in grass if r["wind_ms"] == 0), None)
    return windy, calm


def chosen_scale(windy: list[float]) -> int:
    """The proposed scale: the median of the windy grass durations, in whole seconds."""
    if not windy:
        raise ValueError("no grass row with a published comparison")
    return round(statistics.median(windy))


def clock(seconds: float) -> str:
    minutes = seconds / 60
    if minutes < 90:
        return f"{minutes:.0f} min"
    return f"{minutes / 60:.1f} h"


def speeds_kmh(rows: list[dict], fuel: str, scale_s: float) -> list[tuple[float, float]]:
    """(wind m/s, km/h) of a fuel's simulated spread, if one step lasted ``scale_s`` seconds."""
    return [
        (r["wind_ms"], r["m_per_step"] / scale_s * 3.6) for r in rows if r["fuel"] == fuel
    ]


def report(results: dict) -> list[str]:
    rows = results["rows"]
    windy, calm = implied_durations(rows)
    scale = chosen_scale(windy)
    lines = [
        "Step duration implied by the published grass model (Cheney et al. 1998):",
        *(
            f"  wind {r['wind_ms']:g} m/s: {r['implied_step_s']:.1f} s"
            for r in rows
            if r["fuel"] == "grass" and r.get("implied_step_s") is not None and r["wind_ms"] >= 3
        ),
        f"  wind 0 m/s (not used): {calm:.0f} s" if calm is not None else "  wind 0 m/s: n/a",
        f"  range at 3 m/s and more: {min(windy):.1f} to {max(windy):.1f} s",
        f"Proposed scale (median, whole seconds): {scale} s per step",
        "",
        f"The app's simulation lengths at {scale} s per step:",
        *(f"  {n:>4} steps = {clock(n * scale)}" for n in APP_STEP_COUNTS),
        "",
        "The model's own speeds if one step lasted that long (not evidence):",
    ]
    for fuel in ("grass", "shrub", "forest"):
        speeds = speeds_kmh(rows, fuel, scale)
        if speeds:
            low, high = min(s for _, s in speeds), max(s for _, s in speeds)
            lines.append(f"  {fuel}: {low:.1f} to {high:.1f} km/h, calm to 12 m/s")
    kresna = APP_STEP_COUNTS[1] * scale
    days = KRESNA_REAL_FIRE_DAYS
    lines += [
        "",
        f"Kresna demo run, 400 steps: {clock(kresna)} at that scale, against the "
        f"{days[0]} to {days[1]} days of the real fire of August 2017.",
    ]
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--results", type=Path, default=DEFAULT_RESULTS)
    args = parser.parse_args(argv)
    results = json.loads(args.results.read_text(encoding="utf-8"))
    print("\n".join(report(results)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
