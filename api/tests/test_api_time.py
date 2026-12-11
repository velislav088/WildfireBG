# SPDX-License-Identifier: GPL-3.0-or-later
"""Submissions in simulated time (ADR-0029 items 9, 10 and 13): horizon_min and horizons_min."""

from pathlib import Path
from typing import Any

import numpy as np
import pytest
from conftest import FakeEngine, make_tile
from fastapi.testclient import TestClient

from wildfirebg_api.main import create_app
from wildfirebg_api.settings import Settings

# A schema 2 config as the calibrated model will have it: 0.2 s per metre, so 6 s on 30 m cells.
SCHEMA_2_CONFIG = """schema_version: 2
model_version: "0.4-test"
time_basis: calibrated-0.4
step_s_per_m: 0.2
"""


def timed_app(tmp_path: Path, queue: Any, config_text: str = SCHEMA_2_CONFIG) -> Any:
    root = tmp_path / "timed"
    landscapes = root / "landscapes"
    fuel = np.ones((4, 4), dtype="uint8")
    make_tile(landscapes / "synthetic-01", "Synthetic hills", "EPSG:32635", 350000, 4740000, fuel)
    config = root / "model.yaml"
    config.write_text(config_text, encoding="utf-8")
    settings = Settings(
        database_url=queue.database_url,
        landscapes_dir=landscapes,
        runs_dir=root / "runs",
        engine_config=config,
        environment="development",
        require_capable_worker=False,
    )
    app = create_app(settings, queue=queue, engine=FakeEngine())
    return TestClient(app), app.state.service


@pytest.fixture
def timed(tmp_path: Path, queue: Any, payload: Any) -> Any:
    client, service = timed_app(tmp_path, queue)
    body = {key: value for key, value in payload.items() if key != "max_steps"}
    with client:
        yield client, service, body


def error(response: Any, code: str) -> None:
    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == code


def engine_request(service: Any, response: Any) -> dict:
    assert response.status_code == 202, response.text
    return service.queue.get(response.json()["id"])["engine_request"]


def test_horizon_min_becomes_steps_of_the_landscapes_step(timed: Any) -> None:
    client, service, body = timed
    response = client.post("/v1/runs", json=body | {"horizon_min": 180})
    sent = engine_request(service, response)
    # 180 minutes at 6 s per step: 1,800 steps, more than 1,000, so request schema 2.
    assert sent["max_steps"] == 1800
    assert sent["schema_version"] == 2
    assert "horizons_min" not in sent
    stored = service.queue.get(response.json()["id"])["request"]
    assert stored["horizon_min"] == 180 and "max_steps" not in stored
    echoed = client.get(f"/v1/runs/{response.json()['id']}").json()["request"]
    assert echoed["horizon_min"] == 180
    assert echoed.get("max_steps") is None


def test_a_short_run_without_horizons_keeps_request_schema_1(timed: Any) -> None:
    client, service, body = timed
    sent = engine_request(service, client.post("/v1/runs", json=body | {"horizon_min": 60}))
    assert sent == {
        "schema_version": 1,
        "ignition": {"row": 1, "col": 1},
        "wind": body["wind"],
        "ensemble": {"size": body["ensemble_size"], "seed": sent["ensemble"]["seed"]},
        "max_steps": 600,
    }
    sent = engine_request(service, client.post("/v1/runs", json=body | {"max_steps": 1000}))
    assert sent["schema_version"] == 1 and sent["max_steps"] == 1000
    sent = engine_request(service, client.post("/v1/runs", json=body | {"max_steps": 1001}))
    assert sent["schema_version"] == 2 and sent["max_steps"] == 1001


def test_horizons_are_passed_to_the_engine_with_request_schema_2(timed: Any) -> None:
    client, service, body = timed
    response = client.post("/v1/runs", json=body | {"horizon_min": 60, "horizons_min": [15, 60]})
    sent = engine_request(service, response)
    assert sent["schema_version"] == 2
    assert sent["max_steps"] == 600
    assert sent["horizons_min"] == [15, 60]
    assert service.queue.get(response.json()["id"])["request"]["horizons_min"] == [15, 60]


def test_horizons_with_max_steps_must_lie_within_the_run(timed: Any) -> None:
    client, service, body = timed
    # 20 steps of 6 s are 2 minutes.
    sent = engine_request(
        service, client.post("/v1/runs", json=body | {"max_steps": 20, "horizons_min": [1, 2]})
    )
    assert sent["horizons_min"] == [1, 2]
    error(
        client.post("/v1/runs", json=body | {"max_steps": 20, "horizons_min": [3]}),
        "invalid_request",
    )
    error(
        client.post("/v1/runs", json=body | {"horizon_min": 60, "horizons_min": [61]}),
        "invalid_request",
    )


@pytest.mark.parametrize(
    "change",
    [
        {},
        {"max_steps": 20, "horizon_min": 60},
        {"horizon_min": 0},
        {"horizon_min": -5},
        {"horizon_min": "60"},
        {"horizon_min": 60.0},
        {"horizon_min": True},
        {"horizon_min": 60, "horizons_min": []},
        {"horizon_min": 60, "horizons_min": [30, 30]},
        {"horizon_min": 60, "horizons_min": [40, 30]},
        {"horizon_min": 60, "horizons_min": [0]},
        {"horizon_min": 60, "horizons_min": ["30"]},
        {"horizon_min": 60, "horizons_min": [1.5]},
        {"horizon_min": 60, "horizons_min": 30},
    ],
    ids=repr,
)
def test_malformed_time_requests_are_invalid(timed: Any, change: dict) -> None:
    client, service, body = timed
    error(client.post("/v1/runs", json=body | change), "invalid_request")
    assert service.queue.cluster.stats()["queue_length"] == 0


@pytest.mark.parametrize(
    "change",
    [
        {"horizon_min": 721},
        {"max_steps": 7201},
        {"max_steps": 50001},
        {"horizon_min": 720, "horizons_min": [1, 2, 3, 4, 5, 6, 7]},
    ],
    ids=repr,
)
def test_time_requests_over_a_limit_are_limit_exceeded(timed: Any, change: dict) -> None:
    client, service, body = timed
    error(client.post("/v1/runs", json=body | change), "limit_exceeded")
    assert service.queue.cluster.stats()["queue_length"] == 0


def test_the_cap_is_twelve_hours_in_steps_of_this_model(timed: Any) -> None:
    client, service, body = timed
    sent = engine_request(service, client.post("/v1/runs", json=body | {"horizon_min": 720}))
    assert sent["max_steps"] == 7200
    sent = engine_request(service, client.post("/v1/runs", json=body | {"max_steps": 7200}))
    assert sent["max_steps"] == 7200
    sent = engine_request(
        service,
        client.post(
            "/v1/runs", json=body | {"horizon_min": 720, "horizons_min": [1, 2, 3, 4, 5, 720]}
        ),
    )
    assert sent["horizons_min"] == [1, 2, 3, 4, 5, 720]


def test_under_a_schema_1_config_the_step_is_the_configs(
    tmp_path: Path, queue: Any, payload: Any
) -> None:
    config = "schema_version: 1\nmodel_version: m1\ntime_step_s: 12\n"
    client, service = timed_app(tmp_path, queue, config)
    body = {key: value for key, value in payload.items() if key != "max_steps"}
    with client:
        sent = engine_request(service, client.post("/v1/runs", json=body | {"horizon_min": 180}))
        assert sent["max_steps"] == 900 and sent["schema_version"] == 1
        sent = engine_request(service, client.post("/v1/runs", json=body | {"max_steps": 3600}))
        assert sent["schema_version"] == 2
        error(client.post("/v1/runs", json=body | {"max_steps": 3601}), "limit_exceeded")


def test_the_model_and_its_step_come_from_one_config_read(
    tmp_path: Path, queue: Any, payload: Any
) -> None:
    # The listing reads the config first; a later change to the file must not pair the old
    # step with the new model (or the reverse) in a submission. Both change at the next start.
    client, service = timed_app(
        tmp_path, queue, "schema_version: 1\nmodel_version: m1\ntime_step_s: 12\n"
    )
    body = {key: value for key, value in payload.items() if key != "max_steps"}
    with client:
        assert client.get("/v1/landscapes").json()["items"][0]["time_step_s"] == 12
        service.settings.engine_config.write_text(SCHEMA_2_CONFIG, encoding="utf-8")
        response = client.post("/v1/runs", json=body | {"horizon_min": 180})
        row = service.queue.get(response.json()["id"])
        assert row["model_version"] == "m1"
        assert row["engine_request"]["max_steps"] == 900
        assert client.get("/v1/landscapes").json()["items"][0]["time_step_s"] == 12


def test_a_config_without_a_time_basis_refuses_runs(
    tmp_path: Path, queue: Any, payload: Any
) -> None:
    client, _ = timed_app(tmp_path, queue, "model_version: m1\n")
    with client:
        response = client.post("/v1/runs", json=payload)
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "service_unavailable"


def test_a_horizon_min_request_is_replayed_even_when_its_landscape_is_offline(
    timed: Any,
) -> None:
    client, service, body = timed
    headers = {"Idempotency-Key": "time-key-1"}
    request = body | {"horizon_min": 180, "horizons_min": [60, 180]}
    first = client.post("/v1/runs", json=request, headers=headers)
    assert first.status_code == 202
    directory = service.settings.landscapes_dir / "synthetic-01"
    directory.rename(directory.with_name("offline"))
    replay = client.post("/v1/runs", json=request, headers=headers)
    assert replay.status_code == 202
    assert replay.json() == first.json()
    # Explicit nulls are the same request; a change is a conflict.
    nulls = request | {"max_steps": None}
    assert client.post("/v1/runs", json=nulls, headers=headers).json()["id"] == first.json()["id"]
    changed = client.post("/v1/runs", json=request | {"horizon_min": 181}, headers=headers)
    assert changed.status_code == 409


def test_a_submission_uses_one_model_snapshot_while_another_load_races(
    tmp_path: Path, queue: Any, payload: Any, monkeypatch: Any
) -> None:
    import threading

    from wildfirebg_api import service as service_module
    from wildfirebg_api.model_version import ModelConfig
    from wildfirebg_api.run_time import TimeBasis

    client, service = timed_app(tmp_path, queue)
    body = {key: value for key, value in payload.items() if key != "max_steps"}
    old = ModelConfig("m1", TimeBasis(1, 12.0, None))
    new = ModelConfig("m2", TimeBasis(2, None, 0.2))
    entered, release = threading.Event(), threading.Event()
    calls = []

    def reader(config: Path) -> ModelConfig:
        calls.append(config)
        if len(calls) == 1:
            # The first load (the listing) is slow and reads the file after it changed.
            entered.set()
            release.wait(2)
            return new
        return old

    monkeypatch.setattr(service_module, "read_model_config", reader)
    real_fail_stale = service.queue.fail_stale_queued

    def between_conversion_and_pinning(deadline_s: float) -> int:
        release.set()
        listing.join(5)
        return real_fail_stale(deadline_s)

    service.queue.fail_stale_queued = between_conversion_and_pinning
    with client:
        listing = threading.Thread(target=lambda: service.model)
        listing.start()
        assert entered.wait(5)
        response = client.post("/v1/runs", json=body | {"horizon_min": 180})
        listing.join(5)
    row = service.queue.get(response.json()["id"])
    # Whichever load wins, the duration and the pin come from the same model.
    assert (row["model_version"], row["engine_request"]["max_steps"]) in (
        ("m1", 900),
        ("m2", 1800),
    )
