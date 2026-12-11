# SPDX-License-Identifier: GPL-3.0-or-later
"""The worker side of horizons and long runs (ADR-0029 items 9 and 13)."""

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from test_api_time import timed_app

from wildfirebg_api.worker import Worker

HORIZONS = ["burn_probability_15min.tif", "burn_probability_60min.tif"]


@pytest.fixture
def timed(tmp_path: Path, queue: Any, payload: Any) -> Any:
    client, service = timed_app(tmp_path, queue)
    body = {key: value for key, value in payload.items() if key != "max_steps"}
    body |= {"horizon_min": 60, "horizons_min": [15, 60]}
    with client:
        yield client, service, body


def make_worker(service: Any, device: str = "cpu") -> Worker:
    settings = replace(service.settings, engine_device=device)
    return Worker(service.queue, service.engine, service.landscapes, settings)


def run_once(service: Any, device: str = "cpu") -> Worker:
    worker = make_worker(service, device)
    assert worker.once()
    return worker


def stored(service: Any, run_id: str) -> dict[str, bytes]:
    with service.queue.connect() as conn:
        rows = conn.execute(
            "SELECT name, content FROM run_outputs WHERE run_id = %s", (run_id,)
        ).fetchall()
    return {row["name"]: bytes(row["content"]) for row in rows}


def failed_with_engine_error(client: Any, service: Any, run_id: str) -> None:
    run = client.get(f"/v1/runs/{run_id}").json()
    assert run["state"] == "failed"
    assert run["error"]["code"] == "engine_error"
    assert stored(service, run_id) == {}


def test_the_worker_stores_each_requested_horizon_file(timed: Any) -> None:
    client, service, body = timed
    run_id = client.post("/v1/runs", json=body).json()["id"]
    run_once(service)
    assert client.get(f"/v1/runs/{run_id}").json()["state"] == "succeeded"
    assert sorted(stored(service, run_id)) == sorted(
        ["burn_probability.tif", "run_manifest.json", *HORIZONS]
    )


def test_the_worker_passes_the_apis_step_cap_to_the_engine(timed: Any) -> None:
    client, service, body = timed
    client.post("/v1/runs", json=body)
    run_once(service)
    # Twelve hours of 6 s steps on the 30 m test tile.
    assert service.engine.max_steps == [7200]


def test_under_a_schema_1_config_the_cap_follows_its_step(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    client.post("/v1/runs", json=payload)
    run_once(service)
    assert engine.max_steps == [3600]


def test_a_missing_horizon_file_fails_the_run(timed: Any) -> None:
    client, service, body = timed
    run_id = client.post("/v1/runs", json=body).json()["id"]
    original = service.engine.run

    def without_horizon(request: Any, landscape_dir: Any, out_dir: Any, max_steps: Any = None):
        result = original(request, landscape_dir, out_dir, max_steps)
        (out_dir / HORIZONS[1]).unlink()
        return result

    service.engine.run = without_horizon
    run_once(service)
    failed_with_engine_error(client, service, run_id)


def test_a_horizon_the_manifest_does_not_name_fails_the_run(timed: Any) -> None:
    client, service, body = timed
    run_id = client.post("/v1/runs", json=body).json()["id"]
    service.engine.manifest_extra = {"horizons": [{"minutes": 15, "file": HORIZONS[0]}]}
    run_once(service)
    failed_with_engine_error(client, service, run_id)


@pytest.mark.parametrize("manifest", ["not JSON", "[]", '{"horizons": 7}'])
def test_an_unreadable_manifest_fails_a_run_with_horizons(timed: Any, manifest: str) -> None:
    client, service, body = timed
    run_id = client.post("/v1/runs", json=body).json()["id"]
    original = service.engine.run

    def broken(request: Any, landscape_dir: Any, out_dir: Any, max_steps: Any = None):
        result = original(request, landscape_dir, out_dir, max_steps)
        (out_dir / "run_manifest.json").write_text(manifest)
        return result

    service.engine.run = broken
    run_once(service)
    failed_with_engine_error(client, service, run_id)


def test_an_oversized_horizon_file_fails_the_run(timed: Any) -> None:
    client, service, body = timed
    run_id = client.post("/v1/runs", json=body).json()["id"]
    worker = make_worker(service)
    original = service.engine.run

    def oversized(request: Any, landscape_dir: Any, out_dir: Any, max_steps: Any = None):
        result = original(request, landscape_dir, out_dir, max_steps)
        largest = max(path.stat().st_size for path in out_dir.iterdir())
        worker.settings.max_output_bytes = largest
        (out_dir / HORIZONS[0]).write_bytes(b"\0" * (largest + 1))
        return result

    service.engine.run = oversized
    worker.once()
    failed_with_engine_error(client, service, run_id)


def test_only_requested_horizons_with_the_engines_names_are_stored(timed: Any) -> None:
    client, service, body = timed
    run_id = client.post("/v1/runs", json=body).json()["id"]
    original = service.engine.run

    def extra_entries(request: Any, landscape_dir: Any, out_dir: Any, max_steps: Any = None):
        result = original(request, landscape_dir, out_dir, max_steps)
        (out_dir / "burn_probability_30min.tif").write_bytes(b"II*\0 not asked for")
        (out_dir / "secret.tif").write_bytes(b"II*\0 foreign")
        path = out_dir / "run_manifest.json"
        manifest = json.loads(path.read_text())
        manifest["horizons"] = [
            *manifest["horizons"],
            {"minutes": 30, "file": "burn_probability_30min.tif"},
            {"minutes": 15, "file": "secret.tif"},
            {"minutes": "60", "file": "../burn_probability_60min.tif"},
            "not an object",
        ]
        path.write_text(json.dumps(manifest))
        return result

    service.engine.run = extra_entries
    run_once(service)
    assert client.get(f"/v1/runs/{run_id}").json()["state"] == "succeeded"
    assert sorted(stored(service, run_id)) == sorted(
        ["burn_probability.tif", "run_manifest.json", *HORIZONS]
    )
