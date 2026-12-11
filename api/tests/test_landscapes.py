# SPDX-License-Identifier: GPL-3.0-or-later
"""Landscape discovery: several roots, unbuilt tiles and the north-west origin (T-013)."""

import json
import os
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from conftest import FakeEngine, make_tile
from fastapi.testclient import TestClient
from pyproj import Transformer

from wildfirebg_api.main import create_app
from wildfirebg_api.settings import Settings
from wildfirebg_api.worker import Worker

# A 4 x 4 stand-in for the Kresna tile: UTM zone 34N, top-left corner taken from the
# real manifest. Column 3 is unburnable (fuel 0), like the Struma river.
KRESNA_LEFT, KRESNA_TOP = 670920.0, 4637490.0


def kresna_fixture(root: Path) -> None:
    fuel = np.full((4, 4), 3, dtype="uint8")
    fuel[:, 3] = 0
    make_tile(root / "kresna", "Kresna Gorge", "EPSG:32634", KRESNA_LEFT, KRESNA_TOP, fuel)


def to_lonlat(epsg: int, x: float, y: float) -> tuple[float, float]:
    return Transformer.from_crs(epsg, 4326, always_xy=True).transform(x, y)


def expected_bounds(epsg: int, left: float, top: float, size: float) -> dict[str, float]:
    corners = [to_lonlat(epsg, x, y) for x in (left, left + size) for y in (top - size, top)]
    return {
        "south": min(lat for _, lat in corners),
        "west": min(lon for lon, _ in corners),
        "north": max(lat for _, lat in corners),
        "east": max(lon for lon, _ in corners),
    }


def test_synthetic_bounds_enclose_all_four_grid_corners(setup: Any) -> None:
    item = setup[0].get("/v1/landscapes").json()["items"][0]
    assert item["bounds"] == pytest.approx(expected_bounds(32635, 350000, 4740000, 120))


def test_real_kresna_bounds_come_from_committed_manifest(two_roots: Any) -> None:
    client, service, _ = two_roots
    manifest = json.loads(
        (Path(__file__).parents[2] / "data/landscapes/kresna/manifest.json").read_text()
    )
    root = service.settings.extra_landscapes_dirs[0]
    # A metadata-only reproduction of the real tile; no raw landscape data required.
    make_tile(
        root / "full-kresna",
        manifest["name"],
        manifest["crs"],
        KRESNA_LEFT,
        KRESNA_TOP,
        np.ones((512, 512), dtype="uint8"),
    )
    (root / "full-kresna/manifest.json").write_text(json.dumps(manifest))
    item = next(i for i in client.get("/v1/landscapes").json()["items"] if i["id"] == "full-kresna")
    west, south, east, north = manifest["bounds"]["lonlat"]
    assert item["bounds"] == {"south": south, "west": west, "north": north, "east": east}
    assert item["bounds"] == pytest.approx(
        expected_bounds(32634, KRESNA_LEFT, KRESNA_TOP, 512 * 30), abs=1e-6
    )


@pytest.fixture
def two_roots(tmp_path: Any, queue: Any) -> Any:
    synthetic_root = tmp_path / "runtime"
    make_tile(
        synthetic_root / "synthetic-01",
        "Synthetic hills",
        "EPSG:32635",
        350000,
        4740000,
        np.ones((4, 4), dtype="uint8"),
    )
    repository_root = tmp_path / "repository"
    kresna_fixture(repository_root)
    config = tmp_path / "model.yaml"
    config.write_text("schema_version: 1\nmodel_version: 0.1-provisional\ntime_step_s: 12\n")
    settings = Settings(
        database_url=queue.database_url,
        landscapes_dir=synthetic_root,
        extra_landscapes_dirs=[repository_root],
        runs_dir=tmp_path / "runs",
        engine_config=config,
        environment="development",
        require_capable_worker=False,
    )
    engine = FakeEngine()
    with TestClient(create_app(settings, queue=queue, engine=engine)) as client:
        yield client, client.app.state.service, engine


def test_listing_reports_the_north_west_origin(setup: Any) -> None:
    client, _, _ = setup
    item = client.get("/v1/landscapes").json()["items"][0]
    lon, lat = to_lonlat(32635, 350000, 4740000)
    assert item["origin"] == pytest.approx({"lat": lat, "lon": lon})


def test_extra_root_lists_kresna_next_to_synthetic(two_roots: Any) -> None:
    client, _, _ = two_roots
    items = client.get("/v1/landscapes").json()["items"]
    assert [item["id"] for item in items] == ["synthetic-01", "kresna"]
    kresna = items[1]
    lon, lat = to_lonlat(32634, KRESNA_LEFT, KRESNA_TOP)
    assert kresna == {
        "id": "kresna",
        "name": "Kresna Gorge",
        "rows": 4,
        "cols": 4,
        "cell_size_m": 30.0,
        "origin": pytest.approx({"lat": lat, "lon": lon}),
        "bounds": pytest.approx(expected_bounds(32634, KRESNA_LEFT, KRESNA_TOP, 120)),
        "time_step_s": 12.0,
    }
    # The origin of the listing and of a run result are the same point.
    assert 41.7 < lat < 41.9 and 23.0 < lon < 23.1


def test_run_on_kresna_succeeds_and_reports_its_grid(two_roots: Any) -> None:
    client, service, engine = two_roots
    lon, lat = to_lonlat(32634, KRESNA_LEFT + 45, KRESNA_TOP - 45)
    response = client.post(
        "/v1/runs",
        json={
            "landscape_id": "kresna",
            "ignition": {"lat": lat, "lon": lon},
            "wind": {"speed_ms": 6.0, "toward_deg": 225.0},
            "ensemble_size": 10,
            "max_steps": 20,
        },
    )
    assert response.status_code == 202, response.text
    assert Worker(service.queue, engine, service.landscapes, service.settings).once()
    assert engine.requests[0]["ignition"] == {"row": 1, "col": 1}
    url = response.json()["links"]["self"]
    assert client.get(url).json()["state"] == "succeeded"
    grid = client.get(url + "/result").json()["grid"]
    listed = client.get("/v1/landscapes").json()["items"][1]
    assert grid["origin"] == listed["origin"]
    assert grid["bounds"] == listed["bounds"]


def test_bounds_are_response_only(setup: Any, payload: Any) -> None:
    client, _, _ = setup
    response = client.post(
        "/v1/runs",
        json=payload
        | {
            "bounds": {
                "south": 0,
                "west": 0,
                "north": 1,
                "east": 1,
            }
        },
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"


@pytest.mark.parametrize(
    "lonlat",
    [
        [24, 42, 23, 43],
        [23, 43, 24, 42],
        [23, 42, 24],
        [23, 42, 24, float("nan")],
        [23, 42, 181, 43],
    ],
)
def test_malformed_manifest_bounds_use_existing_error(setup: Any, lonlat: Any) -> None:
    client, service, _ = setup
    path = service.settings.landscapes_dir / "synthetic-01/manifest.json"
    data = json.loads(path.read_text())
    path.write_text(json.dumps(data | {"bounds": {"lonlat": lonlat}}))
    response = client.get("/v1/landscapes")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "service_unavailable"


@pytest.mark.parametrize(
    ("x", "y", "code"),
    [
        (KRESNA_LEFT + 105, KRESNA_TOP - 45, "ignition_not_burnable"),
        (KRESNA_LEFT - 1000, KRESNA_TOP + 1000, "ignition_outside_landscape"),
    ],
)
def test_kresna_ignition_errors(two_roots: Any, x: float, y: float, code: str) -> None:
    client, _, _ = two_roots
    lon, lat = to_lonlat(32634, x, y)
    response = client.post(
        "/v1/runs",
        json={
            "landscape_id": "kresna",
            "ignition": {"lat": lat, "lon": lon},
            "wind": {"speed_ms": 6.0, "toward_deg": 225.0},
            "ensemble_size": 10,
            "max_steps": 20,
        },
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == code


@pytest.mark.parametrize("present", [[], ["fuel.tif"], ["elevation.tif"]])
def test_unbuilt_tile_is_skipped_and_api_still_lists_synthetic(
    setup: Any, payload: Any, present: list[str]
) -> None:
    # The Kresna manifest is in git but its rasters are not: a checkout without the
    # built tile must still start and serve synthetic-01.
    client, service, _ = setup
    kresna = service.settings.landscapes_dir / "kresna"
    built = service.settings.landscapes_dir.parent / "built"
    kresna_fixture(built)
    kresna.mkdir()
    for name in ["manifest.json", *present]:
        (kresna / name).write_bytes((built / "kresna" / name).read_bytes())
    assert client.get("/v1/health").status_code == 200
    items = client.get("/v1/landscapes").json()["items"]
    assert [item["id"] for item in items] == ["synthetic-01"]
    response = client.post("/v1/runs", json=payload | {"landscape_id": "kresna"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "landscape_not_found"


def test_first_root_wins_for_duplicate_ids(two_roots: Any) -> None:
    client, service, _ = two_roots
    duplicate = service.settings.extra_landscapes_dirs[0]
    make_tile(
        duplicate / "synthetic-01",
        "Shadowed copy",
        "EPSG:32635",
        0,
        0,
        np.ones((2, 2), dtype="uint8"),
    )
    items = client.get("/v1/landscapes").json()["items"]
    assert [(item["id"], item["name"]) for item in items] == [
        ("synthetic-01", "Synthetic hills"),
        ("kresna", "Kresna Gorge"),
    ]


def test_extra_roots_come_from_the_environment(monkeypatch: Any, tmp_path: Any) -> None:
    roots = os.pathsep.join([str(tmp_path / "a"), str(tmp_path / "b")])
    monkeypatch.setenv("WILDFIRE_EXTRA_LANDSCAPES_DIRS", roots)
    assert Settings().extra_landscapes_dirs == [tmp_path / "a", tmp_path / "b"]
    monkeypatch.delenv("WILDFIRE_EXTRA_LANDSCAPES_DIRS")
    assert Settings().extra_landscapes_dirs == []


def test_missing_extra_root_is_ignored(setup: Any, tmp_path: Any) -> None:
    client, service, _ = setup
    service.landscapes.roots.append(tmp_path / "does-not-exist")
    assert [item["id"] for item in client.get("/v1/landscapes").json()["items"]] == ["synthetic-01"]
