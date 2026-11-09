# SPDX-License-Identifier: GPL-3.0-or-later
"""Drive the running local demo in a real browser and record evidence (M-07, WIL-22).

Not a unit test. Needs a started stack (scripts/dev/demo.ps1 start) and
`pip install playwright rasterio pyproj` plus `python -m playwright install chromium`.

    python scripts/dev/demo_evidence.py --web http://127.0.0.1:5173 \
        --api http://127.0.0.1:8000 --landscapes data/landscapes runs/local-demo/landscapes \
        --out docs/demo/screenshots

The committed PNGs were reduced to a 256-colour palette with Pillow afterwards.

For each scenario it picks the ignition by clicking the map, reads the coordinates the
app shows, and checks the fuel class under them in the landscape's fuel.tif before it
submits. It prints one JSON line per run and writes runs.json next to the screenshots.
"""

import argparse
import json
import time
import urllib.request
from pathlib import Path

import rasterio
from playwright.sync_api import Page, sync_playwright
from pyproj import Transformer

DESKTOP = {"width": 1280, "height": 800}
PHONE = {"width": 360, "height": 780}
FOREST = 3
SHOT_NAMES = {
    "synthetic": "desktop-synthetic",
    "kresna": "desktop-kresna",
    "outside": "desktop-outside",
    "phone": "phone-360-synthetic",
}


def api_json(api: str, path: str) -> dict:
    with urllib.request.urlopen(api + path, timeout=30) as response:
        return json.loads(response.read())


class Tile:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        manifest = json.loads((directory / "manifest.json").read_text())
        self.to_grid = Transformer.from_crs(4326, manifest["crs"], always_xy=True)

    def fuel(self, lat: float, lon: float) -> int | None:
        """Fuel class at a point, or None outside the tile."""
        with rasterio.open(self.directory / "fuel.tif") as raster:
            x, y = self.to_grid.transform(lon, lat)
            row, col = raster.index(x, y)
            if not (0 <= row < raster.height and 0 <= col < raster.width):
                return None
            return int(raster.read(1, window=((row, row + 1), (col, col + 1)))[0, 0])


def shown_point(page: Page) -> tuple[float, float]:
    # "Ignition: 41.80123°, 23.15012°" (English locale, en-US number format).
    text = page.locator(".coordinates").inner_text()
    lat, lon = (float(part.strip(" °")) for part in text.split(":", 1)[1].split(","))
    return lat, lon


def click_until(page: Page, tile: Tile, accept, offsets) -> tuple[float, float, int | None]:
    box = page.locator(".map").bounding_box()
    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    for dx, dy in offsets:
        page.mouse.click(cx + dx, cy + dy)
        lat, lon = shown_point(page)
        fuel = tile.fuel(lat, lon)
        if accept(fuel):
            return lat, lon, fuel
    raise RuntimeError("No acceptable ignition found")


def spiral(step: int = 6, rings: int = 12):
    yield 0, 0
    for ring in range(1, rings + 1):
        for i in range(-ring, ring + 1):
            for dx, dy in ((i, -ring), (ring, i), (-i, ring), (-ring, -i)):
                yield dx * step, dy * step


def choose(page: Page, landscape: str) -> None:
    select = page.locator("#landscape")
    select.locator(f'option[value="{landscape}"]').wait_for(state="attached")
    select.select_option(landscape)
    page.wait_for_timeout(1200)  # fitBounds animation and OSM tiles


def run_scenario(page: Page, args, name: str, landscape: str, tile: Tile, device_label: str,
                 outside: bool = False) -> dict:
    page.goto(args.web)
    page.locator("#landscape option").first.wait_for(state="attached")
    choose(page, landscape)
    if outside:
        for _ in range(3):
            page.get_by_title("Zoom out").click()
            page.wait_for_timeout(400)
        box = page.locator(".map").bounding_box()
        offsets = [(-box["width"] * 0.42, -box["height"] * 0.42)]
        lat, lon, fuel = click_until(page, tile, lambda f: f is None, offsets)
    else:
        wanted = (lambda f: f == FOREST) if args.forest.get(landscape) else (lambda f: f)
        lat, lon, fuel = click_until(page, tile, wanted, spiral())
    page.fill("#speed", "6")
    started = time.monotonic()
    page.get_by_role("button", name="Run simulation").click()
    record = {
        "scenario": name,
        "landscape": landscape,
        "viewport": f"{page.viewport_size['width']}x{page.viewport_size['height']}",
        "ignition": {"lat": lat, "lon": lon, "fuel_class": fuel},
        "wind_speed_ms": 6,
        "members": 500,
    }
    if outside:
        alert = page.get_by_role("alert")
        alert.wait_for(timeout=30000)
        record.update(
            error_text=alert.inner_text(),
            overlay_rendered=page.locator(".probability-image").count() > 0,
            browser_wall_ms=round((time.monotonic() - started) * 1000),
        )
    else:
        page.locator(".probability-image").wait_for(state="visible", timeout=args.timeout_s * 1000)
        page.wait_for_function(
            "() => [...document.querySelectorAll('.probability-image')]"
            ".every(i => i.complete && i.naturalWidth > 0)"
        )
        record["browser_wall_ms"] = round((time.monotonic() - started) * 1000)
        page.wait_for_timeout(1500)  # tiles under the fitted overlay
        run_id = page.locator(".run-id").inner_text().removeprefix("Run ").strip()
        run = api_json(args.api, f"/v1/runs/{run_id}")
        manifest = api_json(args.api, f"/v1/runs/{run_id}/manifest")
        image = page.locator(".probability-image").first
        record.update(
            run_id=run_id,
            state=run["state"],
            members=run["request"]["ensemble_size"],
            device=manifest.get("device"),
            engine_runtime_ms=manifest.get("runtime_ms"),
            overlay_rendered=image.evaluate("i => i.naturalWidth") > 0,
            overlay_pixels=image.evaluate("i => [i.naturalWidth, i.naturalHeight]"),
        )
    record["horizontal_overflow"] = page.evaluate(
        "() => document.documentElement.scrollWidth > window.innerWidth"
    )
    record["device_requested"] = device_label
    shot = args.out / f"{SHOT_NAMES.get(name, name)}.png"
    page.screenshot(path=str(shot), full_page=True)
    record["screenshot"] = shot.as_posix()
    print(json.dumps(record), flush=True)
    return record


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--web", required=True)
    parser.add_argument("--api", required=True)
    parser.add_argument("--landscapes", nargs="+", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scenarios", nargs="+",
                        default=["synthetic", "kresna", "outside", "phone"])
    parser.add_argument("--device-label", default="cpu")
    parser.add_argument("--prefix", default="")
    parser.add_argument("--timeout-s", type=int, default=300)
    args = parser.parse_args()
    args.forest = {"kresna": True}
    args.out.mkdir(parents=True, exist_ok=True)

    def tile(landscape_id: str) -> Tile:
        for root in args.landscapes:
            if (root / landscape_id / "fuel.tif").is_file():
                return Tile(root / landscape_id)
        raise SystemExit(f"{landscape_id}: fuel.tif not found under {args.landscapes}")

    plan = {
        "synthetic": ("desktop", "synthetic-01", False),
        "kresna": ("desktop", "kresna", False),
        "outside": ("desktop", "kresna", True),
        "phone": ("phone", "synthetic-01", False),
    }
    records = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for scenario in args.scenarios:
            device, landscape, outside = plan[scenario]
            context = browser.new_context(
                viewport=PHONE if device == "phone" else DESKTOP,
                device_scale_factor=1,
                is_mobile=device == "phone",
                has_touch=device == "phone",
            )
            page = context.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda exc, sink=errors: sink.append(str(exc)))
            record = run_scenario(page, args, args.prefix + scenario, landscape, tile(landscape),
                                  args.device_label, outside)
            record["browser_errors"] = errors
            records.append(record)
            context.close()
        browser.close()
    (args.out / f"{args.prefix}runs.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    main()
