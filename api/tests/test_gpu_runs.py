# SPDX-License-Identifier: GPL-3.0-or-later
"""Only GPU workers take runs over 1,000 steps (ADR-0029 item 13)."""

from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from conftest import FakeEngine
from test_api_time import timed_app

from wildfirebg_api.worker import Worker

SHORT = {"schema_version": 1, "max_steps": 1000}
LONG = {"schema_version": 2, "max_steps": 1001}


def submit(queue: Any, engine_request: dict, model_version: str = "m1") -> str:
    request = {"landscape_id": "synthetic-01", "ensemble_size": 5}
    row = queue.submit(request, engine_request, 7, "203.0.113.9", 1000, model_version=model_version)
    return row["id"]


def test_migration_adds_the_worker_device_and_applies_twice(queue: Any) -> None:
    queue.migrate()
    queue.migrate()
    with queue.connect() as conn:
        column = conn.execute(
            """SELECT data_type, is_nullable FROM information_schema.columns
            WHERE table_schema = current_schema() AND table_name = 'worker_models'
            AND column_name = 'device'"""
        ).fetchone()
    assert column == {"data_type": "text", "is_nullable": "YES"}


def test_a_cpu_worker_skips_long_runs_and_takes_short_ones(queue: Any) -> None:
    long_run = submit(queue, LONG)
    short_run = submit(queue, SHORT)
    claimed = queue.claim(model_version="m1", gpu=False)
    assert claimed is not None and claimed["id"] == short_run
    assert queue.claim(model_version="m1", gpu=False) is None
    assert queue.get(long_run)["state"] == "queued"


def test_a_gpu_worker_takes_the_oldest_run_of_any_length(queue: Any) -> None:
    long_run = submit(queue, LONG)
    short_run = submit(queue, SHORT)
    assert queue.claim(model_version="m1", gpu=True)["id"] == long_run
    assert queue.claim(model_version="m1", gpu=True)["id"] == short_run


def test_a_claim_without_a_device_is_a_cpu_claim(queue: Any) -> None:
    submit(queue, LONG)
    assert queue.claim(model_version="m1") is None


@pytest.mark.parametrize(
    "device,gpu", [("cpu", False), ("cuda", True), ("auto", True), (None, False)]
)
def test_only_a_cuda_or_auto_worker_counts_for_a_long_run(
    queue: Any, device: str | None, gpu: bool
) -> None:
    queue.report_model("i1", "m1", ["synthetic-01"], device=device)
    assert queue.capable_worker_seen("m1", "synthetic-01")
    assert queue.capable_worker_seen("m1", "synthetic-01", gpu=True) is gpu
    assert not queue.capable_worker_seen("m2", "synthetic-01", gpu=True)


def test_a_report_updates_the_device(queue: Any) -> None:
    queue.report_model("i1", "m1", device="cuda")
    queue.report_model("i1", "m1", device="cpu")
    assert not queue.capable_worker_seen("m1", gpu=True)


def worker(service: Any, device: str) -> Worker:
    settings = replace(service.settings, engine_device=device)
    return Worker(service.queue, FakeEngine(), service.landscapes, settings)


def test_a_long_run_needs_a_live_gpu_worker_at_submission(
    tmp_path: Path, queue: Any, payload: Any
) -> None:
    client, service = timed_app(tmp_path, queue)
    service.settings.require_capable_worker = True
    body = {key: value for key, value in payload.items() if key != "max_steps"}
    with client:
        cpu = worker(service, "cpu")
        long_run = client.post("/v1/runs", json=body | {"horizon_min": 180})
        assert long_run.status_code == 503
        assert long_run.json()["error"]["code"] == "service_unavailable"
        assert long_run.headers["Retry-After"] == "60"
        # 100 minutes at 6 s are exactly 1,000 steps: a CPU worker may take it.
        assert client.post("/v1/runs", json=body | {"horizon_min": 100}).status_code == 202
        worker(service, "auto")
        accepted = client.post("/v1/runs", json=body | {"horizon_min": 180})
        assert accepted.status_code == 202
        # The CPU worker computes the short run and leaves the long one.
        assert cpu.once()
        assert not cpu.once()
        assert service.queue.get(accepted.json()["id"])["state"] == "queued"


def test_a_worker_declares_its_configured_device(tmp_path: Path, queue: Any) -> None:
    _, service = timed_app(tmp_path, queue)
    worker(service, "cuda")
    with queue.connect() as conn:
        rows = conn.execute("SELECT device FROM worker_models").fetchall()
    assert rows == [{"device": "cuda"}]
