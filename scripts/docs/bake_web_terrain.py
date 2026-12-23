# SPDX-License-Identifier: GPL-3.0-or-later
"""Bake the 3D terrain of the web pages (T-088) from the deck's engine data.

This file writes the 0.3 back-test run of /kresna. The home page's 0.4 demo has its own script,
scripts/docs/bake_home_demo.py, which calls bake() with a smaller arrival scale.

The web app has no elevation endpoint (docs/api.md, contract v1), so the 3D views read small static
files baked here from the motion deck's data (scripts/docs/bake_deck_data.py: the Kresna tile and
the demo run, row 247, column 262, 6 m/s toward 225 degrees, seed 42, 500 members, 400 steps). The
512 x 512 grid of 30 m cells is reduced to 256 x 256 cells of 60 m, small enough for git:

    height.png       16-bit (red high byte, green low byte), the mean elevation, scaled to meta.elevation [min, max]
    fuel.png         8-bit grey, the fuel class of the cell's top-left source cell
    probability.png  8-bit grey, the mean burn probability, 0..255 for 0..1
    arrival.png      16-bit (red high byte, green low byte), the earliest mean arrival in steps times the scale in meta.json (100 here), 0 for never
    meta.json        bounds, elevation range, ignition, wind, demo run, model, fuel, scar rings

    python scripts/docs/bake_web_terrain.py --deck-data dist-docs/deck-data \
        --out web/public/terrain/kresna
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

SOURCE = 512
FACTOR = 2
SIZE = SOURCE // FACTOR


def _read(path: Path, dtype: str) -> np.ndarray:
    return np.fromfile(path, dtype=dtype).reshape(SOURCE, SOURCE)


def _blocks(a: np.ndarray) -> np.ndarray:
    return a.reshape(SIZE, FACTOR, SIZE, FACTOR).swapaxes(1, 2).reshape(SIZE, SIZE, FACTOR * FACTOR)


def reduce_mean(a: np.ndarray) -> np.ndarray:
    return _blocks(a.astype(np.float64)).mean(axis=2)


def reduce_arrival(a: np.ndarray) -> np.ndarray:
    """The earliest arrival of the block's burnt cells, -1 where none of them burnt."""
    b = _blocks(a.astype(np.float64))
    b = np.where(b < 0, np.inf, b)
    m = b.min(axis=2)
    return np.where(np.isinf(m), -1.0, m)


def encode_u16(a: np.ndarray) -> Image.Image:
    """A 16-bit value as two 8-bit channels (red the high byte, green the low byte): a browser
    canvas reads every PNG at 8 bits a channel, so a 16-bit grey PNG would lose its low byte."""
    v = np.clip(np.rint(a), 0, 65535).astype(np.uint16)
    rgb = np.stack([v >> 8, v & 0xFF, np.zeros_like(v)], axis=-1).astype(np.uint8)
    return Image.fromarray(rgb)


def encode_u8(a: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(np.rint(a), 0, 255).astype(np.uint8))


def bake(deck: Path, out: Path, arrival_scale: int = 100) -> dict:
    """Write the terrain folder. Returns its meta.json plus `burned_ha_exact`, the areas before rounding."""
    src = json.loads((deck / "meta.json").read_text(encoding="utf-8"))
    if (src["rows"], src["cols"]) != (SOURCE, SOURCE):
        raise SystemExit(f"expected a {SOURCE} x {SOURCE} grid, got {src['rows']} x {src['cols']}")
    elevation = reduce_mean(_read(deck / "elevation.f32", "<f4"))
    fuel = _read(deck / "fuel.u8", "u1")[::FACTOR, ::FACTOR]
    size = src["demo"]["size"]
    # Arrival is stored as steps * scale + 1 in 16 bits: refuse a run that would wrap.
    if src["demo"]["max_steps"] * arrival_scale + 1 > 65535:
        raise SystemExit(
            f"{src['demo']['max_steps']} steps at scale {arrival_scale} do not fit in 16 bits; use a smaller arrival_scale"
        )
    probability = reduce_mean(_read(deck / "demo_counts.u16", "<u2")) / size
    arrival = reduce_arrival(_read(deck / "demo_arrival.f32", "<f4"))

    low, high = float(elevation.min()), float(elevation.max())
    out.mkdir(parents=True, exist_ok=True)
    encode_u16((elevation - low) / (high - low) * 65535).save(out / "height.png", optimize=True)
    encode_u8(fuel).save(out / "fuel.png", optimize=True)
    # Eight bits would round the rarest burned cells to 0 and hide them from the replay, so a cell
    # that burned at least once is never stored below 1.
    p8 = np.where(probability > 0, np.maximum(1, np.rint(probability * 255)), 0)
    encode_u8(p8).save(out / "probability.png", optimize=True)
    encode_u16(np.where(arrival < 0, 0, arrival * arrival_scale + 1)).save(out / "arrival.png", optimize=True)

    cell_ha = (src["cell_size_m"] * FACTOR) ** 2 / 1e4
    burned_ha = {
        "p50": float((probability >= 0.5).sum()) * cell_ha,
        "any": float((probability > 0).sum()) * cell_ha,
    }
    scale = 1 / FACTOR
    meta = {
        "source": src.get("source", "scripts/docs/bake_web_terrain.py from scripts/docs/bake_deck_data.py"),
        "rows": SIZE,
        "cols": SIZE,
        "cell_size_m": src["cell_size_m"] * FACTOR,
        "bounds_utm": src["bounds_utm"],
        "crs": "EPSG:32634",
        "elevation": {"min": round(low, 1), "max": round(high, 1)},
        "arrival": {
            "unit": "steps",
            "scale": arrival_scale,
            "encoding": f"value = steps * {arrival_scale} + 1, 0 = never",
        },
        "ignition": {k: v * scale for k, v in src["ignition"].items()},
        "wind": src["wind"],
        "demo": src["demo"],
        # A schema 2 source states its step in demo.time_step_s and has no schema 1 model block.
        **{k: src[k] for k in ("time_step_s", "model") if k in src},
        "fuel": src["fuel"],
        "burned_ha": {k: round(v) for k, v in burned_ha.items()},
        "scar": {
            "area_ha": src["scar"]["area_ha"],
            "rings": [[[round(x * scale, 2), round(y * scale, 2)] for x, y in ring] for ring in src["scar"]["rings"]],
        },
    }
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    return {**meta, "burned_ha_exact": burned_ha}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--deck-data", type=Path, default=Path("dist-docs/deck-data"))
    parser.add_argument("--out", type=Path, default=Path("web/public/terrain/kresna"))
    args = parser.parse_args()
    meta = bake(args.deck_data, args.out)
    total = sum(f.stat().st_size for f in args.out.iterdir())
    print(f"wrote {args.out} ({total / 1024:.0f} KiB), elevation {meta['elevation']}")


if __name__ == "__main__":
    main()
