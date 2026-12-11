# SPDX-License-Identifier: GPL-3.0-or-later
"""The rollout fence of ADR-0029: a worker computes only runs accepted for its own model."""

from pathlib import Path
from typing import Any

import numpy as np
import psycopg
import pytest

from wildfirebg_api.model_version import read_model_version

REPOSITORY_CONFIG = Path(__file__).resolve().parents[2] / "config" / "spread_model.yaml"


def test_read_model_version_returns_value(tmp_path: Path) -> None:
    config = tmp_path / "model.yaml"
    config.write_text('schema_version: 1\nmodel_version: "0.3-provisional"\n', encoding="utf-8")
    assert read_model_version(config) == "0.3-provisional"


@pytest.mark.parametrize(
    "body", ["schema_version: 1\n", 'model_version: ""\n', "model_version: 3\n"]
)
def test_read_model_version_rejects_missing(tmp_path: Path, body: str) -> None:
    config = tmp_path / "model.yaml"
    config.write_text(body, encoding="utf-8")
    with pytest.raises(ValueError, match="model_version missing in model.yaml"):
        read_model_version(config)


def test_repository_config_has_model_version() -> None:
    assert read_model_version(REPOSITORY_CONFIG)


def submit(queue: Any, model_version: str | None = None) -> str:
    request = {"landscape_id": "synthetic-01", "max_steps": 20, "ensemble_size": 5}
    row = queue.submit(
        request, {"schema_version": 1}, 7, "203.0.113.9", 1000, model_version=model_version
    )
    return row["id"]


def state(queue: Any, run_id: str) -> str:
    return queue.get(run_id)["state"]


def test_claim_by_matching_worker(queue: Any) -> None:
    run_id = submit(queue, "m1")
    claimed = queue.claim(model_version="m1")
    assert claimed is not None and claimed["id"] == run_id
    assert state(queue, run_id) == "running"


def test_claim_skips_runs_for_other_models(queue: Any) -> None:
    older = submit(queue, "m0")
    newer = submit(queue, "m1")
    claimed = queue.claim(model_version="m1")
    assert claimed is not None and claimed["id"] == newer
    assert state(queue, older) == "queued"
    assert queue.claim(model_version="m1") is None


def test_claim_without_declared_version_is_refused(queue: Any) -> None:
    run_id = submit(queue, "m1")
    with queue.connect() as conn, pytest.raises(psycopg.Error) as caught:
        conn.execute("UPDATE runs SET state = 'running' WHERE id = %s", (run_id,))
    assert caught.value.sqlstate == "WF001"
    assert state(queue, run_id) == "queued"


def test_claim_with_another_declared_version_is_refused(queue: Any) -> None:
    run_id = submit(queue, "m1")
    with queue.connect() as conn, pytest.raises(psycopg.Error) as caught:
        conn.execute("SELECT set_config('wildfire.worker_model_version', 'm0', true)")
        conn.execute("UPDATE runs SET state = 'running' WHERE id = %s", (run_id,))
    assert caught.value.sqlstate == "WF001"


def test_claim_without_version_takes_only_legacy_runs(queue: Any) -> None:
    pinned = submit(queue, "m1")
    assert queue.claim() is None
    assert state(queue, pinned) == "queued"


def test_unpinned_run_only_for_workers_without_a_version(queue: Any) -> None:
    run_id = submit(queue)
    assert queue.claim(model_version="m1") is None
    with pytest.raises(psycopg.Error) as refused, queue.connect() as conn:
        conn.execute("SELECT set_config('wildfire.worker_model_version', 'm1', true)")
        conn.execute("UPDATE runs SET state = 'running' WHERE id = %s", (run_id,))
    assert refused.value.sqlstate == "WF001"
    assert queue.claim()["id"] == run_id


def test_migration_pins_live_runs_to_the_model_before_the_fence(queue: Any) -> None:
    queued, running, finished = submit(queue), submit(queue), submit(queue)
    with queue.connect() as conn:
        conn.execute("UPDATE runs SET state = 'running' WHERE id = %s", (running,))
        conn.execute("UPDATE runs SET state = 'succeeded' WHERE id = %s", (finished,))
        conn.execute("ALTER TABLE runs DROP COLUMN model_version")
    queue.migrate()
    pinned = {run_id: queue.get(run_id)["model_version"] for run_id in (queued, running, finished)}
    # The literal in migration 0007 is the model that existed before the fence, for ever.
    assert pinned == {queued: "0.3-provisional", running: "0.3-provisional", finished: None}
    # The migration runs at every start; later unpinned rows are not pinned again.
    later = submit(queue)
    queue.migrate()
    assert queue.get(later)["model_version"] is None


def test_migration_runs_twice(queue: Any) -> None:
    queue.migrate()
    queue.migrate()
    run_id = submit(queue, "m1")
    assert queue.claim(model_version="m1")["id"] == run_id


def age_queued(queue: Any, run_id: str, minutes: int, created_minutes: int | None = None) -> None:
    with queue.connect() as conn:
        conn.execute(
            "UPDATE runs SET queued_at = CURRENT_TIMESTAMP - %s * interval '1 minute',"
            " created_at = CURRENT_TIMESTAMP - %s * interval '1 minute' WHERE id = %s",
            (minutes, created_minutes if created_minutes is not None else minutes, run_id),
        )


def test_report_model_and_capable_worker_seen(queue: Any) -> None:
    queue.report_model("i1", "m1", ["synthetic-01"])
    assert queue.capable_worker_seen("m1")
    assert queue.capable_worker_seen("m1", "synthetic-01")
    assert not queue.capable_worker_seen("m1", "kresna-2017")
    assert not queue.capable_worker_seen("m2")
    assert not queue.capable_worker_seen("m1", within_s=0)
    queue.report_model("i1", "m2", [])
    assert not queue.capable_worker_seen("m2", "synthetic-01")
    assert not queue.capable_worker_seen("m1")
    queue.report_model("i2", "m2")
    assert queue.capable_worker_seen("m2", "kresna-2017")


def test_fail_stale_queued_fails_old_runs_only(queue: Any) -> None:
    old = submit(queue, "m1")
    fresh = submit(queue, "m1")
    age_queued(queue, old, 31)
    assert queue.fail_stale_queued(1800) == 1
    failed = queue.get(old)
    assert failed["state"] == "failed"
    assert failed["error"]["code"] == "service_unavailable"
    assert failed["finished_at"] is not None
    assert state(queue, fresh) == "queued"


def test_deadline_counts_from_requeue(queue: Any) -> None:
    run_id = submit(queue, "m1")
    age_queued(queue, run_id, 1, created_minutes=40)
    assert queue.fail_stale_queued(1800) == 0
    assert state(queue, run_id) == "queued"


def fence_app(tmp_path: Path, queue: Any) -> Any:
    from conftest import FakeEngine, make_tile
    from fastapi.testclient import TestClient

    from wildfirebg_api.main import create_app
    from wildfirebg_api.settings import Settings

    tmp_path = tmp_path / "fence"
    landscapes = tmp_path / "landscapes"
    fuel = np.ones((4, 4), dtype="uint8")
    make_tile(landscapes / "synthetic-01", "Synthetic hills", "EPSG:32635", 350000, 4740000, fuel)
    config = tmp_path / "model.yaml"
    config.write_text("schema_version: 1\nmodel_version: m1\ntime_step_s: 12\n", encoding="utf-8")
    settings = Settings(
        database_url=queue.database_url,
        landscapes_dir=landscapes,
        runs_dir=tmp_path / "runs",
        engine_config=config,
        environment="development",
        require_capable_worker=True,
    )
    app = create_app(settings, queue=queue, engine=FakeEngine())
    return TestClient(app), app.state.service, settings


def test_submit_refused_when_no_capable_worker(tmp_path: Path, queue: Any, payload: Any) -> None:
    client, _, _ = fence_app(tmp_path, queue)
    with client:
        refused = client.post("/v1/runs", json=payload)
        assert refused.status_code == 503
        assert refused.json()["error"]["code"] == "service_unavailable"
        assert refused.headers["Retry-After"] == "60"
        queue.report_model("i1", "m0")
        assert client.post("/v1/runs", json=payload).status_code == 503
        queue.report_model("i2", "m1", ["kresna-2017"])
        assert client.post("/v1/runs", json=payload).status_code == 503
        # An unknown landscape is still a 404, not a 503.
        unknown = client.post("/v1/runs", json={**payload, "landscape_id": "nowhere"})
        assert unknown.status_code == 404
        queue.report_model("i2", "m1", ["synthetic-01"])
        accepted = client.post("/v1/runs", json=payload)
        assert accepted.status_code == 202
        assert queue.get(accepted.json()["id"])["model_version"] == "m1"


def test_worker_claims_with_its_model_version(tmp_path: Path, queue: Any, payload: Any) -> None:
    from conftest import FakeEngine

    from wildfirebg_api.worker import Worker

    client, service, settings = fence_app(tmp_path, queue)
    with client:
        other = submit(queue, "m0")
        worker = Worker(queue, FakeEngine(), service.landscapes, settings)
        assert worker.model_version == "m1"
        assert queue.capable_worker_seen("m1")
        own = client.post("/v1/runs", json=payload).json()["id"]
        assert worker.once()
        assert state(queue, own) == "succeeded"
        assert state(queue, other) == "queued"
        assert not worker.once()


def test_polling_a_stale_run_fails_it(tmp_path: Path, queue: Any, payload: Any) -> None:
    client, _, _ = fence_app(tmp_path, queue)
    with client:
        queue.report_model("i1", "m1")
        run_id = client.post("/v1/runs", json=payload).json()["id"]
        assert client.get(f"/v1/runs/{run_id}").json()["state"] == "queued"
        age_queued(queue, run_id, 31)
        polled = client.get(f"/v1/runs/{run_id}").json()
        assert polled["state"] == "failed"
        assert polled["error"]["code"] == "service_unavailable"


def test_worker_does_not_apply_the_deadline(tmp_path: Path, queue: Any) -> None:
    from conftest import FakeEngine

    from wildfirebg_api.worker import Worker

    _, service, settings = fence_app(tmp_path, queue)
    run_id = submit(queue, "m0")
    age_queued(queue, run_id, 31)
    Worker(queue, FakeEngine(), service.landscapes, settings).once()
    assert state(queue, run_id) == "queued"


def test_snapshot_engine_config_is_content_addressed(tmp_path: Path) -> None:
    from wildfirebg_api.model_version import snapshot_engine_config

    config = tmp_path / "model.yaml"
    config.write_text("model_version: m1\n", encoding="utf-8")
    runs = tmp_path / "runs"
    first = snapshot_engine_config(config, runs)
    assert first.parent == runs and first.name.startswith("engine-config-")
    assert first.read_bytes() == config.read_bytes()
    assert snapshot_engine_config(config, runs) == first
    config.write_text("model_version: m2\n", encoding="utf-8")
    assert read_model_version(first) == "m1"
    assert snapshot_engine_config(config, runs) != first
    assert not list(runs.glob(".*.partial"))


def test_worker_declares_and_runs_one_config_copy(tmp_path: Path, queue: Any) -> None:
    from dataclasses import replace

    from wildfirebg_api.worker import build_worker

    _, _, settings = fence_app(tmp_path, queue)
    worker = build_worker(replace(settings, engine_bin=tmp_path / "wildfire-sim"))
    assert worker.engine.config == worker.settings.engine_config.resolve()
    assert worker.settings.engine_config.parent == settings.runs_dir
    # A pull in the checkout after the start changes neither the declaration nor the engine input.
    settings.engine_config.write_text("model_version: m2\n", encoding="utf-8")
    assert worker.model_version == "m1"
    assert read_model_version(worker.engine.config) == "m1"


def test_heartbeat_reports_without_rescanning_landscapes(tmp_path: Path, queue: Any) -> None:
    from conftest import FakeEngine

    from wildfirebg_api.worker import Worker

    _, service, settings = fence_app(tmp_path, queue)
    scans = []
    original = service.landscapes.servable
    service.landscapes.servable = lambda: scans.append(1) or original()
    worker = Worker(queue, FakeEngine(), service.landscapes, settings)
    assert len(scans) == 1
    assert queue.capable_worker_seen("m1", "synthetic-01")
    worker._servable_at = float("-inf")
    worker.announce()
    assert len(scans) == 1


def test_concurrent_poll_sees_the_failed_state(tmp_path: Path, queue: Any, payload: Any) -> None:
    client, service, _ = fence_app(tmp_path, queue)
    with client:
        queue.report_model("i1", "m1")
        run_id = client.post("/v1/runs", json=payload).json()["id"]
        age_queued(queue, run_id, 31)
        real = queue.fail_stale_queued

        def other_poll_wins(deadline_s: float) -> int:
            real(deadline_s)
            return 0

        service.queue.fail_stale_queued = other_poll_wins
        assert client.get(f"/v1/runs/{run_id}").json()["state"] == "failed"
