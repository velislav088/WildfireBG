# SPDX-License-Identifier: GPL-3.0-or-later
"""Run outputs stored in PostgreSQL (ADR-0019, sections 1 and 2)."""

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from wildfirebg_api.main import create_app
from wildfirebg_api.models import ApiError, ErrorCode
from wildfirebg_api.settings import Settings
from wildfirebg_api.worker import OUTPUT_NAMES, RETENTION_SWEEP_INTERVAL_S, Worker

TIFF = b"II*\x00" + bytes(range(256)) * 8
MANIFEST = json.dumps({"schema_version": 1, "device": "cpu"}).encode()


def error(response: Any, status: int, code: str) -> None:
    assert response.status_code == status
    assert response.json()["error"]["code"] == code


def stored(service: Any, run_id: str) -> dict[str, bytes]:
    with service.queue.connect() as conn:
        rows = conn.execute(
            "SELECT name, content FROM run_outputs WHERE run_id = %s", (run_id,)
        ).fetchall()
    return {row["name"]: bytes(row["content"]) for row in rows}


def worker(setup: Any) -> Worker:
    _, service, engine = setup
    return Worker(service.queue, engine, service.landscapes, service.settings)


def test_migration_creates_run_outputs_and_applies_twice(queue: Any) -> None:
    queue.migrate()
    with queue.connect() as conn:
        columns = conn.execute(
            """SELECT column_name, data_type FROM information_schema.columns
            WHERE table_schema = current_schema() AND table_name = 'run_outputs'
            ORDER BY ordinal_position"""
        ).fetchall()
        key = conn.execute(
            """SELECT a.attname FROM pg_index i
            JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = ANY(i.indkey)
            WHERE i.indrelid = 'run_outputs'::regclass AND i.indisprimary ORDER BY a.attnum"""
        ).fetchall()
        cascade = conn.execute(
            """SELECT confdeltype FROM pg_constraint
            WHERE conrelid = 'run_outputs'::regclass AND contype = 'f'"""
        ).fetchone()
    assert [(c["column_name"], c["data_type"]) for c in columns] == [
        ("run_id", "text"),
        ("name", "text"),
        ("content", "bytea"),
        ("stored_at", "timestamp with time zone"),
    ]
    assert [k["attname"] for k in key] == ["run_id", "name"]
    assert cascade["confdeltype"] in ("c", b"c")


def test_worker_stores_the_allowlisted_outputs_with_the_state_change(
    setup: Any, payload: Any
) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    assert stored(service, run_id) == {}
    assert worker(setup).once()
    assert client.get(f"/v1/runs/{run_id}").json()["state"] == "succeeded"
    assert sorted(stored(service, run_id)) == sorted(OUTPUT_NAMES)
    assert OUTPUT_NAMES == ("burn_probability.tif", "run_manifest.json")


def test_lost_lease_stores_nothing(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    run = service.queue.claim(model_version="0.1-provisional", lease_seconds=60)
    with service.queue.connect() as conn:
        conn.execute(
            "UPDATE runs SET lease_until = CURRENT_TIMESTAMP - interval '1 second' WHERE id = %s",
            (run_id,),
        )
    outputs = {"burn_probability.tif": TIFF, "run_manifest.json": MANIFEST}
    assert not service.queue.finish(run, None, outputs)
    assert client.get(f"/v1/runs/{run_id}").json()["state"] != "succeeded"
    assert stored(service, run_id) == {}


def test_stale_worker_cannot_overwrite_another_workers_result(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    first = service.queue.claim(model_version="0.1-provisional", lease_seconds=0)
    assert service.queue.requeue_expired() == 1
    second = service.queue.claim(model_version="0.1-provisional", lease_seconds=60)
    current = {"burn_probability.tif": TIFF, "run_manifest.json": MANIFEST}
    assert service.queue.finish(second, None, current)
    late = {"burn_probability.tif": b"late", "run_manifest.json": b"{}"}
    assert not service.queue.finish(first, None, late)
    assert stored(service, run_id) == current


def test_failed_run_stores_no_outputs(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    run = service.queue.claim(model_version="0.1-provisional", lease_seconds=60)
    failure = ApiError(code=ErrorCode.engine_error, message="Engine run failed")
    assert service.queue.finish(run, failure, {"burn_probability.tif": TIFF})
    assert client.get(f"/v1/runs/{run_id}").json()["state"] == "failed"
    assert stored(service, run_id) == {}


def test_routes_return_the_stored_bytes_unchanged(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    run = service.queue.claim(model_version="0.1-provisional", lease_seconds=60)
    outputs = {"burn_probability.tif": TIFF, "run_manifest.json": MANIFEST}
    assert service.queue.finish(run, None, outputs)
    tiff = client.get(f"/v1/runs/{run_id}/burn_probability.tif")
    assert tiff.status_code == 200
    assert tiff.headers["content-type"] == "image/tiff"
    assert hashlib.sha256(tiff.content).hexdigest() == hashlib.sha256(TIFF).hexdigest()
    manifest = client.get(f"/v1/runs/{run_id}/manifest")
    assert manifest.status_code == 200
    assert manifest.headers["content-type"] == "application/json"
    assert manifest.content == MANIFEST
    assert client.get(f"/v1/runs/{run_id}").json()["device"] == "cpu"


def test_output_larger_than_the_limit_fails_the_run(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    service.settings.max_output_bytes = 16
    assert worker(setup).once()
    run = client.get(f"/v1/runs/{run_id}").json()
    assert run["state"] == "failed"
    assert run["error"]["code"] == "engine_error"
    assert stored(service, run_id) == {}


def test_missing_engine_output_fails_the_run(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    original = engine.run

    def without_manifest(
        request: Any, landscape_dir: Any, out_dir: Any, max_steps: Any = None
    ) -> Any:
        result = original(request, landscape_dir, out_dir, max_steps)
        (out_dir / "run_manifest.json").unlink()
        return result

    engine.run = without_manifest
    assert worker(setup).once()
    run = client.get(f"/v1/runs/{run_id}").json()
    assert run["state"] == "failed"
    assert run["error"]["code"] == "engine_error"
    assert stored(service, run_id) == {}


def test_succeeded_run_without_stored_output_is_unavailable(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    assert worker(setup).once()
    with service.queue.connect() as conn:
        conn.execute("DELETE FROM run_outputs WHERE run_id = %s", (run_id,))
    error(client.get(f"/v1/runs/{run_id}/burn_probability.tif"), 503, "service_unavailable")
    error(client.get(f"/v1/runs/{run_id}/manifest"), 503, "service_unavailable")
    metadata = client.get(f"/v1/runs/{run_id}")
    assert metadata.status_code == 200
    assert "device" not in metadata.json()


def test_retention_expires_old_runs_and_deletes_their_outputs(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    old = client.post("/v1/runs", json=payload).json()["id"]
    assert worker(setup).once()
    recent = client.post("/v1/runs", json=payload).json()["id"]
    assert worker(setup).once()
    with service.queue.connect() as conn:
        conn.execute(
            "UPDATE runs SET finished_at = CURRENT_TIMESTAMP - interval '169 hours' WHERE id = %s",
            (old,),
        )
    assert service.settings.output_retention_hours == 168
    assert service.queue.expire_outputs(service.settings.output_retention_hours) == 1
    assert client.get(f"/v1/runs/{old}").json()["state"] == "expired"
    assert stored(service, old) == {}
    for suffix in ("/result", "/burn_probability.tif", "/manifest"):
        error(client.get(f"/v1/runs/{old}{suffix}"), 409, "run_not_ready")
    assert client.get(f"/v1/runs/{recent}").json()["state"] == "succeeded"
    assert sorted(stored(service, recent)) == sorted(OUTPUT_NAMES)
    # Idempotent: nothing is left to expire.
    assert service.queue.expire_outputs(service.settings.output_retention_hours) == 0


def test_worker_sweeps_retention_at_most_every_ten_minutes(
    setup: Any, payload: Any, monkeypatch: Any
) -> None:
    _, service, _ = setup
    calls = []
    monkeypatch.setattr(service.queue, "expire_outputs", lambda hours: calls.append(hours) or 0)
    clock = [1000.0]
    monkeypatch.setattr("wildfirebg_api.worker.time.monotonic", lambda: clock[0])
    assert RETENTION_SWEEP_INTERVAL_S == 600
    instance = worker(setup)
    instance.once()
    instance.once()
    assert calls == [168]
    clock[0] += RETENTION_SWEEP_INTERVAL_S - 1
    instance.once()
    assert calls == [168]
    clock[0] += 1
    instance.once()
    assert calls == [168, 168]


@pytest.mark.parametrize("keep", [False, True])
def test_worker_removes_its_attempt_directory_unless_told_to_keep_it(
    setup: Any, payload: Any, keep: bool
) -> None:
    client, service, _ = setup
    service.settings.keep_run_files = keep
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    assert worker(setup).once()
    row = service.queue.get(run_id)
    attempt = service.settings.runs_dir / row["id"] / row["lease_token"]
    assert attempt.is_dir() is keep
    assert (attempt / "burn_probability.tif").is_file() is keep
    # The stored copy does not depend on the local files.
    assert client.get(f"/v1/runs/{run_id}/burn_probability.tif").status_code == 200


def test_failed_attempt_directory_is_removed_too(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    engine.exit_code = 5
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    assert worker(setup).once()
    row = service.queue.get(run_id)
    assert row["state"] == "failed"
    assert not (service.settings.runs_dir / row["id"] / row["lease_token"]).exists()


def test_api_serves_results_without_the_runs_directory(
    setup: Any, payload: Any, tmp_path: Path
) -> None:
    client, service, engine = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    assert worker(setup).once()
    empty = tmp_path / "empty-runs"
    empty.mkdir()
    settings = Settings(
        database_url=service.settings.database_url,
        landscapes_dir=service.settings.landscapes_dir,
        runs_dir=empty,
        engine_config=service.settings.engine_config,
        environment="development",
    )
    from fastapi.testclient import TestClient

    with TestClient(create_app(settings, queue=service.queue, engine=engine)) as other:
        assert other.get(f"/v1/runs/{run_id}/burn_probability.tif").content[:2] == b"II"
        assert other.get(f"/v1/runs/{run_id}/manifest").json()["request"] == engine.requests[0]
        assert other.get(f"/v1/runs/{run_id}/result").status_code == 200
    assert list(empty.iterdir()) == []


@pytest.mark.parametrize(
    "name,value",
    [("WILDFIRE_MAX_OUTPUT_BYTES", "0"), ("WILDFIRE_OUTPUT_RETENTION_HOURS", "0")],
)
def test_output_settings_reject_non_positive_values(
    monkeypatch: Any, name: str, value: str
) -> None:
    monkeypatch.setenv(name, value)
    with pytest.raises(ValueError):
        Settings()


def test_output_settings_defaults_and_environment(monkeypatch: Any) -> None:
    for name in (
        "WILDFIRE_MAX_OUTPUT_BYTES",
        "WILDFIRE_OUTPUT_RETENTION_HOURS",
        "WILDFIRE_KEEP_RUN_FILES",
    ):
        monkeypatch.delenv(name, raising=False)
    defaults = Settings()
    assert defaults.max_output_bytes == 16777216
    assert defaults.output_retention_hours == 168
    assert defaults.keep_run_files is False
    monkeypatch.setenv("WILDFIRE_MAX_OUTPUT_BYTES", "1024")
    monkeypatch.setenv("WILDFIRE_OUTPUT_RETENTION_HOURS", "24")
    monkeypatch.setenv("WILDFIRE_KEEP_RUN_FILES", "1")
    changed = Settings()
    assert changed.max_output_bytes == 1024
    assert changed.output_retention_hours == 24
    assert changed.keep_run_files is True
