# SPDX-License-Identifier: GPL-3.0-or-later
"""Only GPU workers take runs over 1,000 steps (ADR-0029 item 13)."""

from dataclasses import replace
from pathlib import Path
from typing import Any

import psycopg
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
    claimed = queue.claim(model_version="m1", device="cpu")
    assert claimed is not None and claimed["id"] == short_run
    assert queue.claim(model_version="m1", device="cpu") is None
    assert queue.get(long_run)["state"] == "queued"


def test_a_gpu_worker_takes_the_oldest_run_of_any_length(queue: Any) -> None:
    long_run = submit(queue, LONG)
    short_run = submit(queue, SHORT)
    assert queue.claim(model_version="m1", device="cuda")["id"] == long_run
    assert queue.claim(model_version="m1", device="auto")["id"] == short_run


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


def claim_as_before_this_change(queue: Any, model_version: str) -> dict | None:
    """The claim of a worker on code from before ADR-0029's time: it declares its model only and
    filters by neither device nor request schema (migration 0007, PR #210)."""
    with queue.connect() as conn:
        conn.execute(
            "SELECT set_config('wildfire.worker_model_version', %s, true)", (model_version,)
        )
        return conn.execute(
            """UPDATE runs SET state = 'running', started_at = CURRENT_TIMESTAMP,
            lease_until = CURRENT_TIMESTAMP + interval '45 seconds', lease_token = 'old',
            attempts = attempts + 1
            WHERE id = (SELECT id FROM runs WHERE state = 'queued'
                AND model_version IS NOT DISTINCT FROM %s
                ORDER BY created_at, id FOR UPDATE SKIP LOCKED LIMIT 1)
            RETURNING *""",
            (model_version,),
        ).fetchone()


@pytest.mark.parametrize(
    "engine_request",
    [
        {"schema_version": 2, "max_steps": 1001},
        {"schema_version": 2, "max_steps": 20, "horizons_min": [1]},
        {"schema_version": 2, "max_steps": 20},
    ],
    ids=["long", "horizons", "schema-2"],
)
def test_the_database_refuses_new_runs_to_a_worker_from_before(
    queue: Any, engine_request: dict
) -> None:
    run_id = submit(queue, engine_request)
    with pytest.raises(psycopg.Error) as refused:
        claim_as_before_this_change(queue, "m1")
    assert refused.value.sqlstate == "WF002"
    assert queue.get(run_id)["state"] == "queued"
    # A current worker of the right device takes it.
    assert queue.claim(model_version="m1", device="cuda")["id"] == run_id


def test_a_worker_from_before_still_takes_ordinary_short_runs(queue: Any) -> None:
    run_id = submit(queue, SHORT)
    claimed = claim_as_before_this_change(queue, "m1")
    assert claimed is not None and claimed["id"] == run_id


@pytest.mark.parametrize("device", [None, "cpu"])
def test_the_database_refuses_a_long_run_without_a_declared_gpu(
    queue: Any, device: str | None
) -> None:
    run_id = submit(queue, LONG)
    with queue.connect() as conn, pytest.raises(psycopg.Error) as refused:
        conn.execute("SELECT set_config('wildfire.worker_model_version', 'm1', true)")
        conn.execute("SELECT set_config('wildfire.worker_features', 'time-1', true)")
        if device:
            conn.execute("SELECT set_config('wildfire.worker_device', %s, true)", (device,))
        conn.execute("UPDATE runs SET state = 'running' WHERE id = %s", (run_id,))
    assert refused.value.sqlstate == "WF002"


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


@pytest.mark.parametrize("detour", ["failed", "succeeded", "expired"])
def test_no_detour_into_running_passes_either_fence(queue: Any, detour: str) -> None:
    # A worker role may update runs; a run moved out of queued first must still meet both fences
    # when it enters running.
    long_run = submit(queue, LONG)
    other_model = submit(queue, SHORT, model_version="m0")
    with queue.connect() as conn:
        conn.execute(
            f"UPDATE runs SET state = '{detour}' WHERE id IN (%s, %s)", (long_run, other_model)
        )
    for run_id, sqlstate in ((long_run, "WF002"), (other_model, "WF001")):
        with queue.connect() as conn, pytest.raises(psycopg.Error) as refused:
            conn.execute("SELECT set_config('wildfire.worker_model_version', 'm1', true)")
            conn.execute("UPDATE runs SET state = 'running' WHERE id = %s", (run_id,))
        assert refused.value.sqlstate == sqlstate
        assert queue.get(run_id)["state"] == detour
