#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""One-at-a-time sensitivity sweep of the spread model (T-029, Linear WIL-59).

  python sim/bench/sensitivity.py --engine <wildfire-sim> --landscape data/synthetic/synthetic-01 \
      [--out-csv docs/model/sensitivity.csv] [--out-svg docs/model/sensitivity.svg] [--jobs 8]

Each swept parameter is multiplied by a factor from 0.5 to 1.5 while every other value stays as in
the config given with --config (default config/spread_model-0.3.yaml, the model of the committed
results). The config file in the repository is never written: each variant goes to a
temporary copy. For each variant and each of five fixed ignition cells, the CPU reference engine runs
an ensemble, and the script records the mean burned area per member:

  mean burned area (km^2) = sum over cells of burn_probability x cell area

Fixed conditions: synthetic-01 (512 x 512, 30 m), wind 6 m/s toward 225 degrees (the web app's
default), 200 members, 400 steps, seed 42. Ignition cells are drawn once with a fixed seed from the
burnable cells of the central 256 x 256 window.

Swept parameters:
  fuel_moisture_fraction   multiplies every base_ignition, so it is the same as scaling all base
                           probabilities together. The engine accepts it only in [0, 1]; a variant
                           above 1 (the live config has 1.0) scales every base_ignition by the factor
                           instead, which gives the engine the same products
  wind_coefficient         in schema 2 (per fuel class), every class's coefficient together
  slope_coefficient        likewise
  burn_steps               all burnable classes, rounded to whole steps, at least 1
  base_ignition:<class>    one burnable class at a time, others unchanged (CSV only)

Needs numpy, rasterio and PyYAML (the API environment has them). Writes a CSV and an SVG figure.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import copy
import csv
import json
import pathlib
import subprocess
import tempfile

import numpy as np
import rasterio
import yaml

REPO = pathlib.Path(__file__).resolve().parents[2]
FACTORS = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5]
WIND = {"speed_ms": 6.0, "toward_deg": 225.0}
MEMBERS, STEPS, SEED = 200, 400, 42
IGNITION_SEED, IGNITION_COUNT = 2026, 5

# Figure series: (parameter, label). Colours: validated categorical slots 1-4 (light, dark).
FIGURE_SERIES = [
    ("fuel_moisture_fraction", "fuel_moisture_fraction (all base probabilities)"),
    ("wind_coefficient", "wind_coefficient"),
    ("slope_coefficient", "slope_coefficient"),
    ("burn_steps", "burn_steps (all classes)"),
]
COLOURS = [("#2a78d6", "#3987e5"), ("#eb6834", "#d95926"), ("#1baf7a", "#199e70"), ("#eda100", "#c98500")]
MARKERS = ["circle", "square", "triangle", "diamond"]


def variant(base: dict, parameter: str, factor: float) -> dict:
    c = copy.deepcopy(base)
    if parameter in ("wind_coefficient", "slope_coefficient") and base["schema_version"] == 2:
        for fc in c["fuel_classes"].values():
            fc[parameter] = fc[parameter] * factor
    elif parameter == "fuel_moisture_fraction" and base[parameter] * factor > 1.0:
        # The engine only reads base_ignition x fuel_moisture_fraction (sim/src/precompute.hpp).
        for fc in c["fuel_classes"].values():
            fc["base_ignition"] = fc["base_ignition"] * factor
    elif parameter in ("fuel_moisture_fraction", "wind_coefficient", "slope_coefficient"):
        c[parameter] = base[parameter] * factor
    elif parameter == "burn_steps":
        for fc in c["fuel_classes"].values():
            if fc["base_ignition"] > 0:
                fc["burn_steps"] = max(1, round(fc["burn_steps"] * factor))
    elif parameter.startswith("base_ignition:"):
        name = parameter.split(":", 1)[1]
        for fc in c["fuel_classes"].values():
            if fc["name"] == name:
                fc["base_ignition"] = fc["base_ignition"] * factor
    else:
        raise ValueError(parameter)
    return c


def pick_ignitions(fuel: np.ndarray) -> list[tuple[int, int]]:
    rows, cols = fuel.shape
    r0, c0 = rows // 4, cols // 4
    window = fuel[r0 : r0 + rows // 2, c0 : c0 + cols // 2]
    candidates = np.argwhere(window > 0)
    rng = np.random.default_rng(IGNITION_SEED)
    chosen = candidates[rng.choice(len(candidates), IGNITION_COUNT, replace=False)]
    return [(int(r + r0), int(c + c0)) for r, c in chosen]


def run_one(engine: str, landscape: str, config: dict, ignition: tuple[int, int], cell_km2: float) -> float:
    with tempfile.TemporaryDirectory() as tmp:
        t = pathlib.Path(tmp)
        (t / "config.yaml").write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
        request = {
            "schema_version": 1,
            "ignition": {"row": ignition[0], "col": ignition[1]},
            "wind": WIND,
            "ensemble": {"size": MEMBERS, "seed": SEED},
            "max_steps": STEPS,
        }
        (t / "request.json").write_text(json.dumps(request), encoding="utf-8")
        out = t / "out"
        out.mkdir()
        cmd = [engine, "run", "--config", str(t / "config.yaml"), "--request", str(t / "request.json"),
               "--landscape", landscape, "--out", str(out), "--device", "cpu"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"engine exit {result.returncode}: {result.stdout.strip()} {result.stderr[-400:]}")
        with rasterio.open(out / "burn_probability.tif") as src:
            p = src.read(1).astype(np.float64)
        return float(p.sum() * cell_km2)


def write_svg(path: pathlib.Path, rows: list[dict]) -> None:
    W, H = 760, 460
    left, right, top, bottom = 70, 230, 56, 60
    pw, ph = W - left - right, H - top - bottom
    series = {p: [] for p, _ in FIGURE_SERIES}
    for r in rows:
        if r["parameter"] in series:
            series[r["parameter"]].append((float(r["factor"]), float(r["mean_area_km2"])))
    ymax_data = max(a for pts in series.values() for _, a in pts)
    step = 10 ** np.floor(np.log10(ymax_data))
    for m in (1, 2, 2.5, 5, 10):
        if ymax_data / (m * step) <= 6:
            tick = m * step
            break
    ymax = tick * np.ceil(ymax_data / tick)
    x = lambda f: left + (f - 0.5) / 1.0 * pw
    y = lambda a: top + ph - a / ymax * ph

    css_light = "".join(f".l{i}{{stroke:{l}}}.m{i}{{fill:{l}}}" for i, (l, _) in enumerate(COLOURS))
    css_dark = "".join(f".l{i}{{stroke:{d}}}.m{i}{{fill:{d}}}" for i, (_, d) in enumerate(COLOURS))
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        'font-family="system-ui, -apple-system, Segoe UI, sans-serif" role="img" '
        'aria-labelledby="t d">',
        '<title id="t">Sensitivity of the mean burned area to each model parameter</title>',
        '<desc id="d">Mean burned area per ensemble member on synthetic-01, averaged over five ignition '
        'points, as each parameter is multiplied by 0.5 to 1.5 with the others fixed. Data in '
        'sensitivity.csv.</desc>',
        "<style>",
        ".bg{fill:#fcfcfb}.ink{fill:#0b0b0b}.ink2{fill:#52514e}.grid{stroke:#e4e3df;stroke-width:1}"
        ".axis{stroke:#8a8984;stroke-width:1}.line{fill:none;stroke-width:2}.mk{stroke:#fcfcfb;stroke-width:2}"
        + css_light,
        "@media (prefers-color-scheme: dark){.bg{fill:#1a1a19}.ink{fill:#f0efec}.ink2{fill:#c3c2b7}"
        ".grid{stroke:#33332f}.axis{stroke:#6b6a65}.mk{stroke:#1a1a19}" + css_dark + "}",
        "</style>",
        f'<rect class="bg" width="{W}" height="{H}"/>',
        f'<text class="ink" x="{left}" y="24" font-size="15" font-weight="600">Mean burned area as one '
        "parameter is scaled</text>",
        f'<text class="ink2" x="{left}" y="42" font-size="12">synthetic-01, wind 6 m/s toward 225°, 200 '
        "members, 400 steps, mean of 5 ignition points, CPU engine</text>",
    ]
    t = 0.0
    while t <= ymax + 1e-9:
        yy = y(t)
        out.append(f'<line class="grid" x1="{left}" x2="{left + pw}" y1="{yy:.1f}" y2="{yy:.1f}"/>')
        out.append(f'<text class="ink2" x="{left - 8}" y="{yy + 4:.1f}" font-size="11" text-anchor="end">'
                   f"{t:g}</text>")
        t += tick
    for f in (0.5, 0.75, 1.0, 1.25, 1.5):
        xx = x(f)
        out.append(f'<line class="axis" x1="{xx:.1f}" x2="{xx:.1f}" y1="{top + ph}" y2="{top + ph + 5}"/>')
        out.append(f'<text class="ink2" x="{xx:.1f}" y="{top + ph + 19}" font-size="11" '
                   f'text-anchor="middle">{f:g}×</text>')
    out.append(f'<line class="axis" x1="{left}" x2="{left + pw}" y1="{top + ph}" y2="{top + ph}"/>')
    xb = x(1.0)
    out.append(f'<line class="axis" x1="{xb:.1f}" x2="{xb:.1f}" y1="{top}" y2="{top + ph}" '
               'stroke-dasharray="3 3"/>')
    out.append(f'<text class="ink2" x="{xb + 4:.1f}" y="{top + 10}" font-size="11">current value</text>')
    out.append(f'<text class="ink2" x="{left + pw / 2:.1f}" y="{H - 16}" font-size="12" '
               'text-anchor="middle">Parameter value as a multiple of its value in config/spread_model.yaml</text>')
    out.append(f'<text class="ink2" font-size="12" text-anchor="middle" '
               f'transform="translate(18 {top + ph / 2:.1f}) rotate(-90)">Mean burned area per member (km²)</text>')

    def marker(kind: str, cx: float, cy: float, cls: str) -> str:
        if kind == "circle":
            return f'<circle class="{cls}" cx="{cx:.1f}" cy="{cy:.1f}" r="4.5"/>'
        if kind == "square":
            return f'<rect class="{cls}" x="{cx - 4:.1f}" y="{cy - 4:.1f}" width="8" height="8" rx="1"/>'
        if kind == "triangle":
            return f'<path class="{cls}" d="M{cx:.1f} {cy - 5.5:.1f}L{cx + 5:.1f} {cy + 3.5:.1f}L{cx - 5:.1f} {cy + 3.5:.1f}Z"/>'
        return f'<path class="{cls}" d="M{cx:.1f} {cy - 5.5:.1f}L{cx + 5.5:.1f} {cy:.1f}L{cx:.1f} {cy + 5.5:.1f}L{cx - 5.5:.1f} {cy:.1f}Z"/>'

    label_y = []
    for i, (param, label) in enumerate(FIGURE_SERIES):
        pts = sorted(series[param])
        d = "M" + "L".join(f"{x(f):.1f} {y(a):.1f}" for f, a in pts)
        out.append(f'<path class="line l{i}" d="{d}"/>')
        for f, a in pts:
            out.append(marker(MARKERS[i], x(f), y(a), f"mk m{i}"))
        label_y.append([y(pts[-1][1]), i, label])
    # Direct labels at the right end, nudged apart so they never overlap.
    label_y.sort()
    for k in range(1, len(label_y)):
        label_y[k][0] = max(label_y[k][0], label_y[k - 1][0] + 30)
    for ly, i, label in label_y:
        name, _, note = label.partition(" (")
        out.append(marker(MARKERS[i], left + pw + 24, ly, f"mk m{i}"))
        out.append(f'<text class="ink" x="{left + pw + 34}" y="{ly + 4:.1f}" font-size="12">{name}</text>')
        if note:
            out.append(f'<text class="ink2" x="{left + pw + 34}" y="{ly + 18:.1f}" font-size="11">({note}</text>')
    out.append("</svg>")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--engine", help="path to the wildfire-sim executable (not needed with --figure-only)")
    ap.add_argument("--landscape", default=str(REPO / "data/synthetic/synthetic-01"))
    # The default outputs are the committed record of model 0.3 (docs/model/sensitivity.md), so the
    # default config is 0.3 too. A sweep of the live model names its own --config and outputs.
    ap.add_argument("--config", default=str(REPO / "config/spread_model-0.3.yaml"))
    ap.add_argument("--out-csv", default=str(REPO / "docs/model/sensitivity.csv"))
    ap.add_argument("--out-svg", default=str(REPO / "docs/model/sensitivity.svg"))
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--figure-only", action="store_true", help="redraw the SVG from the existing CSV")
    a = ap.parse_args()
    if a.figure_only:
        with open(a.out_csv, newline="", encoding="utf-8") as f:
            write_svg(pathlib.Path(a.out_svg), list(csv.DictReader(f)))
        return

    base = yaml.safe_load(pathlib.Path(a.config).read_text(encoding="utf-8"))
    land = pathlib.Path(a.landscape)
    manifest = json.loads((land / "manifest.json").read_text(encoding="utf-8"))
    cell_km2 = (manifest["cell_size_m"] / 1000.0) ** 2
    with rasterio.open(land / "fuel.tif") as src:
        fuel = src.read(1)
    ignitions = pick_ignitions(fuel)

    burnable = [fc["name"] for fc in base["fuel_classes"].values() if fc["base_ignition"] > 0]
    parameters = [p for p, _ in FIGURE_SERIES] + [f"base_ignition:{n}" for n in burnable]
    jobs = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as pool:
        for param in parameters:
            for factor in FACTORS:
                cfg = variant(base, param, factor)
                for ig in ignitions:
                    fut = pool.submit(run_one, a.engine, str(land), cfg, ig, cell_km2)
                    jobs[fut] = (param, factor, ig)
        per_run = {k: f.result() for f, k in ((f, jobs[f]) for f in concurrent.futures.as_completed(jobs))}

    rows = []
    for param in parameters:
        for factor in FACTORS:
            areas = [per_run[(param, factor, ig)] for ig in ignitions]
            row = {"parameter": param, "factor": f"{factor:.1f}",
                   "value": json.dumps(variant_value(base, param, factor)),
                   "mean_area_km2": f"{np.mean(areas):.3f}"}
            for k, (ig, area) in enumerate(zip(ignitions, areas)):
                row[f"area_km2_ignition_{k + 1}_r{ig[0]}_c{ig[1]}"] = f"{area:.3f}"
            rows.append(row)
    with open(a.out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    write_svg(pathlib.Path(a.out_svg), rows)

    # Local sensitivity (elasticity): relative change in mean area per relative change in the parameter,
    # from the 0.9x and 1.1x runs.
    print("parameter, elasticity at the current value (from 0.9x and 1.1x), area at 0.5x / 1.0x / 1.5x")
    for param in parameters:
        area = {r["factor"]: float(r["mean_area_km2"]) for r in rows if r["parameter"] == param}
        e = (area["1.1"] - area["0.9"]) / area["1.0"] / 0.2
        print(f"{param}, {e:.2f}, {area['0.5']:.2f} / {area['1.0']:.2f} / {area['1.5']:.2f}")


def variant_value(base: dict, param: str, factor: float):
    sig = lambda v: float(f"{v:.4g}")  # significant figures: schema 2 probabilities are as small as 1e-4
    if param == "fuel_moisture_fraction":
        return sig(base[param] * factor)  # the effective multiplier, also when applied to base_ignition
    c = variant(base, param, factor)
    burnable = [fc for fc in c["fuel_classes"].values() if fc["base_ignition"] > 0]
    if param == "burn_steps":
        return {fc["name"]: fc["burn_steps"] for fc in burnable}
    if param.startswith("base_ignition:"):
        name = param.split(":", 1)[1]
        return next(sig(fc["base_ignition"]) for fc in burnable if fc["name"] == name)
    if c["schema_version"] == 2:
        return {fc["name"]: sig(fc[param]) for fc in burnable}
    return sig(c[param])


if __name__ == "__main__":
    main()
