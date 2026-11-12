# SPDX-License-Identifier: GPL-3.0-or-later
"""Real-engine deployment integration check; run inside the API image."""

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import rasterio
from pyproj import Transformer

origin = sys.argv[1] if len(sys.argv) > 1 else "http://caddy"


def request(path: str, body: dict | None = None) -> bytes:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        origin + path, data=data, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code}: {exc.read().decode()}") from None


assert json.loads(request("/v1/health"))["status"] == "ok"
assert b"<html" in request("/map").lower()
landscapes = json.loads(request("/v1/landscapes"))["items"]
for landscape in landscapes:
    name = landscape["id"]
    directory = Path(os.environ["WILDFIRE_LANDSCAPES_DIR"]) / name
    with rasterio.open(directory / "fuel.tif") as raster:
        import numpy as np

        rows, cols = np.where(raster.read(1) > 0)
        index = len(rows) // 2
        x, y = raster.xy(int(rows[index]), int(cols[index]))
        lon, lat = Transformer.from_crs(raster.crs, 4326, always_xy=True).transform(
            x, y
        )
    submitted = json.loads(
        request(
            "/v1/runs",
            {
                "landscape_id": name,
                "ignition": {"lat": lat, "lon": lon},
                "wind": {"speed_ms": 6, "toward_deg": 90},
                "ensemble_size": 5,
                "max_steps": 10,
            },
        )
    )
    path = submitted["links"]["self"]
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        metadata = json.loads(request(path))
        if metadata["state"] in ("succeeded", "failed", "expired"):
            break
        time.sleep(1)
    assert metadata["state"] == "succeeded", metadata
    result = json.loads(request(path + "/result"))
    assert request(result["burn_probability_url"])[:2] == b"II"
    manifest = json.loads(request(result["manifest_url"]))
    assert manifest["request"]["ensemble"]["seed"] == submitted["seed"]
    version = json.loads(
        subprocess.check_output([os.environ["WILDFIRE_ENGINE_BIN"], "--version"])
    )
    assert (
        manifest["engine_commit"]
        == version["engine_commit"]
        == os.environ.get("WILDFIRE_ENGINE_COMMIT", "unknown")
    )
    print(
        json.dumps(
            {"landscape": name, "id": submitted["id"], "state": metadata["state"]}
        )
    )
