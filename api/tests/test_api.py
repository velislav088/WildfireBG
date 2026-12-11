# SPDX-License-Identifier: GPL-3.0-or-later
import copy
from typing import Any

import pytest

from wildfirebg_api.worker import Worker


def error(response: Any, status: Any, code: Any) -> None:
    assert response.status_code == status, response.text
    body = response.json()["error"]
    assert body["code"] == code
    assert isinstance(body["message"], str)
    assert isinstance(body["details"], dict)


def test_lifecycle_files_and_server_seed(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    assert client.get("/v1/health").json() == {
        "status": "ok",
        "engine_version": "0.1.0",
        "database": "ok",
        "engine_device": "cpu",
    }
    listed = client.get("/v1/landscapes").json()["items"][0]
    assert listed.pop("origin").keys() == {"lat", "lon"}
    bounds = listed.pop("bounds")
    assert bounds.keys() == {"south", "west", "north", "east"}
    assert listed == {
        "id": "synthetic-01",
        "name": "Synthetic hills",
        "rows": 4,
        "cols": 4,
        "cell_size_m": 30.0,
        "time_step_s": 12.0,
    }
    response = client.post("/v1/runs", json=payload)
    assert response.status_code == 202
    submitted = response.json()
    assert submitted["state"] == "queued"
    assert 0 <= submitted["seed"] < 2**64
    url = submitted["links"]["self"]
    metadata = client.get(url).json()
    assert metadata["request"] == payload
    assert metadata["started_at"] is None
    assert metadata["finished_at"] is None
    assert metadata["error"] is None
    error(client.get(url + "/result"), 409, "run_not_ready")
    error(client.get(url + "/burn_probability.tif"), 409, "run_not_ready")
    assert Worker(service.queue, engine, service.landscapes, service.settings).once()
    metadata = client.get(url).json()
    assert metadata["state"] == "succeeded"
    assert metadata["seed"] == submitted["seed"]
    assert metadata["started_at"] and metadata["finished_at"]
    assert engine.requests[0]["ignition"] == {"row": 1, "col": 1}
    assert engine.requests[0]["ensemble"]["seed"] == submitted["seed"]
    result = client.get(url + "/result").json()
    assert result["grid"]["rows"] == 4
    assert result["grid"]["bounds"] == bounds
    assert set(result["grid"]["origin"]) == {"lat", "lon"}
    from pyproj import Transformer

    expected_lon, expected_lat = Transformer.from_crs(32635, 4326, always_xy=True).transform(
        350000, 4740000
    )
    assert result["grid"]["origin"] == pytest.approx({"lat": expected_lat, "lon": expected_lon})
    assert client.get(result["burn_probability_url"]).content[:2] == b"II"
    assert client.get(result["manifest_url"]).json()["request"] == engine.requests[0]


@pytest.mark.parametrize(
    "field,value", [("ensemble_size", 2001), ("max_steps", 3601), ("wind.speed_ms", 30.01)]
)
def test_limits(setup: Any, payload: Any, field: Any, value: Any) -> None:
    client, _, _ = setup
    body = copy.deepcopy(payload)
    if "." in field:
        key, nested = field.split(".")
        body[key][nested] = value
    else:
        body[field] = value
    error(client.post("/v1/runs", json=body), 422, "limit_exceeded")


@pytest.mark.parametrize(
    "change",
    [
        {"unknown": 1},
        {"ensemble_size": 0},
        {"max_steps": -1},
        {"seed": -1},
        {"seed": 2**64},
        {"seed": True},
        {"wind": {"speed_ms": -1, "toward_deg": 1}},
        {"wind": {"speed_ms": 1, "toward_deg": 361}},
        {"wind": {"speed_ms": 1, "toward_deg": 1, "extra": 1}},
        {"ignition": {"lat": 91, "lon": 1}},
    ],
)
def test_strict_invalid_requests(setup: Any, payload: Any, change: Any) -> None:
    error(setup[0].post("/v1/runs", json=payload | change), 422, "invalid_request")


def test_nonfinite_input(setup: Any, payload: Any) -> None:
    import json

    body = json.dumps(payload).replace('"speed_ms": 6.0', '"speed_ms": NaN')
    error(
        setup[0].post("/v1/runs", content=body, headers={"content-type": "application/json"}),
        422,
        "invalid_request",
    )


def test_manifest_grid_must_match_the_fuel_raster(setup: Any, payload: Any) -> None:
    import json

    client, service, _ = setup
    path = service.settings.landscapes_dir / "synthetic-01/manifest.json"
    manifest = json.loads(path.read_text())
    manifest["rows"] = 3
    path.write_text(json.dumps(manifest))
    error(client.post("/v1/runs", json=payload), 503, "service_unavailable")


def test_seed_environment_policy(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    response = client.post("/v1/runs", json=payload | {"seed": 42})
    assert response.json()["seed"] == 42
    service.settings.environment = "production"
    error(client.post("/v1/runs", json=payload | {"seed": 42}), 422, "invalid_request")


def test_landscape_errors(setup: Any, payload: Any) -> None:
    client, _, _ = setup
    error(
        client.post("/v1/runs", json=payload | {"landscape_id": "../secret"}),
        404,
        "landscape_not_found",
    )
    body = payload | {"ignition": {"lat": 0, "lon": 0}}
    error(client.post("/v1/runs", json=body), 422, "ignition_outside_landscape")
    from pyproj import Transformer

    lon, lat = Transformer.from_crs(32635, 4326, always_xy=True).transform(350015, 4739985)
    error(
        client.post("/v1/runs", json=payload | {"ignition": {"lat": lat, "lon": lon}}),
        422,
        "ignition_not_burnable",
    )


@pytest.mark.parametrize("suffix", ["", "/result", "/manifest", "/burn_probability.tif"])
def test_missing_run_and_traversal(setup: Any, suffix: Any) -> None:
    client = setup[0]
    for run_id in ["run_" + "a" * 32, "..%2F..%2Fsecret", "invalid", "%2e%2e"]:
        error(client.get("/v1/runs/" + run_id + suffix), 404, "run_not_found")


def test_rate_limit(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    service.settings.rate_limit_per_hour = 2
    assert client.post("/v1/runs", json=payload).status_code == 202
    assert client.post("/v1/runs", json=payload).status_code == 202
    response = client.post("/v1/runs", json=payload)
    error(response, 429, "rate_limited")
    assert int(response.headers["retry-after"]) > 0


def test_health_engine_unavailable(setup: Any) -> None:
    client, _, engine = setup
    engine.available = False
    error(client.get("/v1/health"), 503, "service_unavailable")


def test_database_unavailable(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    service.queue.database_url = "postgresql://postgres@127.0.0.1:1/postgres?connect_timeout=1"
    error(client.get("/v1/health"), 503, "service_unavailable")
    error(client.post("/v1/runs", json=payload), 503, "service_unavailable")


def test_utc_with_non_utc_database_session(setup: Any, payload: Any) -> None:
    import psycopg

    client, service, _ = setup
    params = psycopg.conninfo.conninfo_to_dict(service.queue.database_url)
    params["options"] += " -c timezone=Europe/Sofia"
    service.queue.database_url = psycopg.conninfo.make_conninfo(**params)
    run = client.post("/v1/runs", json=payload).json()
    created = client.get(run["links"]["self"]).json()["created_at"]
    assert created.endswith("Z") or created.endswith("+00:00")


@pytest.mark.parametrize("content", ["{bad json", "{}", '{"rows": -1}'])
def test_malformed_landscape_returns_stable_error(setup: Any, payload: Any, content: Any) -> None:
    client, service, _ = setup
    path = service.settings.landscapes_dir / "synthetic-01/manifest.json"
    path.write_text(content)
    # Server-side operator data failures must not become unshaped 500 responses.
    from fastapi.testclient import TestClient

    with TestClient(client.app, raise_server_exceptions=False) as safe_client:
        error(safe_client.get("/v1/landscapes"), 503, "service_unavailable")
        error(safe_client.post("/v1/runs", json=payload), 503, "service_unavailable")
