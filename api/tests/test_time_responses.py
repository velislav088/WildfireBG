# SPDX-License-Identifier: GPL-3.0-or-later
"""Time in the responses (ADR-0029 items 9 to 11): run metadata, result, horizons, listing."""

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from test_api_time import timed_app

from wildfirebg_api.worker import Worker

NEW_TIME = {
    "model_version": "0.4-test",
    "time_step_s": 0.2 * 30,
    "time_basis": "calibrated-0.4",
    "outside_calibrated_domain": False,
}
TIME_FIELDS = ("time_step_s", "time_basis", "outside_calibrated_domain")


@pytest.fixture
def timed(tmp_path: Path, queue: Any, payload: Any) -> Any:
    client, service = timed_app(tmp_path, queue)
    body = {key: value for key, value in payload.items() if key != "max_steps"}
    with client:
        yield client, service, body


def finished(client: Any, service: Any, body: dict, manifest: dict | None = None) -> str:
    service.engine.manifest_extra = manifest if manifest is not None else NEW_TIME
    run_id = client.post("/v1/runs", json=body).json()["id"]
    settings = replace(service.settings, engine_device="cpu")
    assert Worker(service.queue, service.engine, service.landscapes, settings).once()
    return run_id


def test_a_new_run_reports_the_engines_time(timed: Any) -> None:
    client, service, body = timed
    run_id = finished(client, service, body | {"horizon_min": 60})
    metadata = client.get(f"/v1/runs/{run_id}").json()
    result = client.get(f"/v1/runs/{run_id}/result").json()
    for response in (metadata, result):
        assert response["time_step_s"] == 0.2 * 30
        assert response["time_basis"] == "calibrated-0.4"
        assert response["outside_calibrated_domain"] is False
    assert result["horizons"] == []


def test_a_run_before_the_adr_is_served_with_the_old_scale(timed: Any) -> None:
    client, service, body = timed
    run_id = finished(client, service, body | {"max_steps": 20}, manifest={})
    for suffix in ("", "/result"):
        response = client.get(f"/v1/runs/{run_id}{suffix}").json()
        assert response["time_step_s"] == 12
        assert response["time_basis"] == "approximate-grass-12s"
        assert response["outside_calibrated_domain"] is True


def test_a_run_with_a_model_but_no_valid_step_has_no_time_fields(timed: Any) -> None:
    client, service, body = timed
    manifest = {"model_version": "0.4-test", "time_basis": "calibrated-0.4"}
    run_id = finished(client, service, body | {"max_steps": 20}, manifest)
    for suffix in ("", "/result"):
        response = client.get(f"/v1/runs/{run_id}{suffix}").json()
        assert not set(TIME_FIELDS) & set(response)


def test_unfinished_runs_have_no_time_fields(timed: Any) -> None:
    client, _, body = timed
    run_id = client.post("/v1/runs", json=body | {"max_steps": 20}).json()["id"]
    assert not set(TIME_FIELDS) & set(client.get(f"/v1/runs/{run_id}").json())


def test_the_result_lists_and_the_api_serves_the_requested_horizons(timed: Any) -> None:
    client, service, body = timed
    run_id = finished(client, service, body | {"horizon_min": 60, "horizons_min": [15, 60]})
    result = client.get(f"/v1/runs/{run_id}/result").json()
    base = f"/v1/runs/{run_id}/outputs"
    assert result["horizons"] == [
        {
            "minutes": 15,
            "file": "burn_probability_15min.tif",
            "url": f"{base}/burn_probability_15min.tif",
        },
        {
            "minutes": 60,
            "file": "burn_probability_60min.tif",
            "url": f"{base}/burn_probability_60min.tif",
        },
    ]
    response = client.get(result["horizons"][0]["url"])
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/tiff"
    assert response.content[:2] == b"II"
    for name in (
        "burn_probability_30min.tif",
        "burn_probability_015min.tif",
        "burn_probability_xmin.tif",
        "burn_probability_0min.tif",
        # Too long for int() in Python 3.12: still a plain 404, never a 500.
        "burn_probability_" + "9" * 4301 + "min.tif",
    ):
        missing = client.get(f"{base}/{name}")
        assert missing.status_code == 404, name
        assert missing.json()["error"]["code"] == "run_not_found"


def test_the_horizon_route_follows_the_other_outputs(timed: Any) -> None:
    client, service, body = timed
    queued = client.post("/v1/runs", json=body | {"horizon_min": 60, "horizons_min": [15]})
    name = "burn_probability_15min.tif"
    not_ready = client.get(f"/v1/runs/{queued.json()['id']}/outputs/{name}")
    assert not_ready.status_code == 409
    assert not_ready.json()["error"]["code"] == "run_not_ready"
    unknown = client.get(f"/v1/runs/run_{'0' * 32}/outputs/{name}")
    assert unknown.status_code == 404
    assert unknown.json()["error"]["code"] == "run_not_found"
    settings = replace(service.settings, engine_device="cpu")
    assert Worker(service.queue, service.engine, service.landscapes, settings).once()
    run_id = queued.json()["id"]
    assert client.get(f"/v1/runs/{run_id}/outputs/{name}").status_code == 200
    with service.queue.connect() as conn:
        conn.execute("DELETE FROM run_outputs WHERE run_id = %s AND name = %s", (run_id, name))
    lost = client.get(f"/v1/runs/{run_id}/outputs/{name}")
    assert lost.status_code == 503
    assert lost.json()["error"]["code"] == "service_unavailable"


def test_the_listing_gives_each_landscapes_step(timed: Any) -> None:
    client, _, _ = timed
    items = client.get("/v1/landscapes").json()["items"]
    assert [item["time_step_s"] for item in items] == [0.2 * 30]


def test_the_listing_under_a_schema_1_config(setup: Any) -> None:
    items = setup[0].get("/v1/landscapes").json()["items"]
    assert [item["time_step_s"] for item in items] == [12]


def test_the_manifest_route_still_returns_the_stored_bytes(timed: Any) -> None:
    client, service, body = timed
    run_id = finished(client, service, body | {"max_steps": 20})
    assert client.get(f"/v1/runs/{run_id}/manifest").json()["time_basis"] == "calibrated-0.4"
    assert json.loads(service.queue.output(run_id, "run_manifest.json"))["model_version"]
