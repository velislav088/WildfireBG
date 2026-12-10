# SPDX-License-Identifier: GPL-3.0-or-later
"""Real-engine deployment integration check; run inside the API image."""

import argparse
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

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("origin", nargs="?", default="http://caddy")
parser.add_argument("--web-only", action="store_true")
args = parser.parse_args()
origin = args.origin


def request(path: str, body: dict | None = None, wait_for_worker_s: float = 0) -> bytes:
    """GET or POST ``path``. A new run may get 503 until the first worker reports (ADR-0029):
    with ``wait_for_worker_s``, retry a 503 for that long."""
    data = json.dumps(body).encode() if body is not None else None
    deadline = time.monotonic() + wait_for_worker_s
    while True:
        req = urllib.request.Request(
            origin + path, data=data, headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            if exc.code == 503 and time.monotonic() < deadline:
                time.sleep(2)
                continue
            raise RuntimeError(f"HTTP {exc.code}: {exc.read().decode()}") from None


assert b"<html" in request("/map").lower()
health_url = origin + "/v1/health"
health_request = urllib.request.Request(
    health_url,
    headers={
        "Accept": "application/json",
        "Referer": origin + "/map",
        "Sec-Fetch-Site": "same-origin",
    },
)
with urllib.request.urlopen(health_request, timeout=15) as response:
    assert response.geturl() == health_url, response.geturl()
    assert response.headers.get_content_type() == "application/json", response.headers
    assert json.load(response)["status"] == "ok"
print("same-origin web and JSON API health passed")
if args.web_only:
    sys.exit(0)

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
            wait_for_worker_s=90,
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
