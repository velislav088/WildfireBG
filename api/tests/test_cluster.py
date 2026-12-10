# SPDX-License-Identifier: GPL-3.0-or-later
import json
from typing import Any

import psycopg
import pytest

from wildfirebg_api.settings import Settings


def submit(setup: Any, payload: Any) -> str:
    response = setup[0].post("/v1/runs", json=payload)
    assert response.status_code == 202
    return response.json()["id"]


def complete(
    queue: Any, run: dict, device: str = "cpu", members: int = 7, runtime: float = 20
) -> None:
    manifest = {"device": device, "ensemble_completed": members, "runtime_ms": runtime}
    assert queue.finish(run, None, {"run_manifest.json": json.dumps(manifest).encode()})


def test_empty_cluster_routes(setup: Any) -> None:
    client = setup[0]
    response = client.get("/v1/workers")
    assert response.status_code == 200
    assert response.json() == {"items": []}
    assert client.get("/v1/stats").json() == {
        "computed_runs": 0,
        "members_simulated": 0,
        "queue_length": 0,
        "devices": [],
    }


def test_public_identity_is_snapshotted_and_expiry_preserves_totals(
    setup: Any, payload: Any
) -> None:
    client, service, _ = setup
    queue = service.queue
    assert queue.cluster.announce("GPU One", "instance-a")
    run_id = submit(setup, payload)
    run = queue.claim(
        model_version="0.1-provisional", worker="private-machine-sentinel", instance_id="instance-a"
    )
    complete(queue, run, "cuda:Test GPU")
    metadata = client.get(f"/v1/runs/{run_id}").json()
    assert metadata["worker"] == "GPU One"
    assert metadata["device"] == "cuda:Test GPU"
    assert "queue_position" not in metadata
    assert all(
        metadata[key] >= 0 for key in ("queue_wait_ms", "run_duration_ms", "total_duration_ms")
    )
    stats = queue.cluster.stats()
    assert stats == {
        "computed_runs": 1,
        "members_simulated": 7,
        "queue_length": 0,
        "devices": [
            {"device": "cuda:Test GPU", "computed_runs": 1, "members_simulated": 7, "share": 1.0}
        ],
    }
    workers = queue.cluster.workers()["items"]
    assert workers[0]["completed_runs"] == 1
    assert workers[0]["median_run_ms"] == 20
    assert workers[0]["device"] == "cuda:Test GPU"
    assert queue.expire_outputs(0) == 1
    assert queue.cluster.stats() == stats
    expired = client.get(f"/v1/runs/{run_id}").json()
    assert expired["worker"] == "GPU One"
    assert "device" not in expired


def test_registry_freshness_busy_and_instance_fencing(setup: Any, payload: Any) -> None:
    queue = setup[1].queue
    assert queue.cluster.announce("GPU One", "first")
    assert not queue.cluster.announce("GPU One", "second")
    assert queue.cluster.announce("GPU Two", "second")
    submit(setup, payload)
    old = queue.claim(
        model_version="0.1-provisional", worker="same-internal-name", instance_id="first"
    )
    rows = queue.cluster.workers()["items"]
    assert [row["state"] for row in rows] == ["busy", "online"]
    with queue.connect() as conn:
        conn.execute(
            "UPDATE worker_registry SET last_seen_at = clock_timestamp() - interval '45 seconds'"
            " WHERE public_name = 'GPU One'"
        )
    row = queue.cluster.workers()["items"][0]
    assert row["state"] == "offline"
    assert row["heartbeat_age_s"] >= 45
    assert row["offline_since"] is not None
    assert queue.cluster.announce("GPU One", "replacement")
    assert not queue.cluster.announce("GPU One", "first")
    assert queue.cluster.workers()["items"][0]["state"] == "online"
    with queue.connect() as conn:
        conn.execute("UPDATE runs SET lease_until = clock_timestamp() - interval '1 second'")
    queue.requeue_expired()
    assert setup[0].get(f"/v1/runs/{old['id']}").json()["worker"] is None
    current = queue.claim(
        model_version="0.1-provisional", worker="same-internal-name", instance_id="replacement"
    )
    assert not queue.finish(
        old, None, {"run_manifest.json": b'{"device":"cpu","ensemble_completed":10}'}
    )
    complete(queue, current, runtime=12)
    assert queue.cluster.stats()["computed_runs"] == 1
    assert queue.cluster.workers()["items"][0]["device"] == "cpu"


def test_queue_position_uses_id_ties_and_unregistered_identity_is_null(
    setup: Any, payload: Any
) -> None:
    ids = sorted([submit(setup, payload), submit(setup, payload)])
    queue = setup[1].queue
    with queue.connect() as conn:
        conn.execute("UPDATE runs SET created_at = CURRENT_TIMESTAMP")
    for position, run_id in enumerate(ids, 1):
        body = setup[0].get(f"/v1/runs/{run_id}").json()
        assert body["queue_position"] == position
        assert body["worker"] is None
    run = queue.claim(
        model_version="0.1-provisional", worker="private-machine-sentinel", instance_id="unknown"
    )
    assert run["id"] == ids[0]
    body = setup[0].get(f"/v1/runs/{run['id']}").json()
    assert body["worker"] is None
    assert "queue_position" not in body


@pytest.mark.parametrize(
    "members,runtime", [(True, True), (-1, -1), (11, float("inf")), (None, None), (2.5, "12")]
)
def test_invalid_metrics_stay_unknown(setup: Any, payload: Any, members: Any, runtime: Any) -> None:
    queue = setup[1].queue
    assert queue.cluster.announce("CPU One", "one")
    submit(setup, payload)
    complete(
        queue,
        queue.claim(model_version="0.1-provisional", instance_id="one"),
        members=members,
        runtime=runtime,
    )
    assert queue.cluster.stats()["members_simulated"] == 0
    assert queue.cluster.stats()["computed_runs"] == 1
    assert queue.cluster.workers()["items"][0]["median_run_ms"] is None


def test_stats_group_unknown_devices_and_use_verified_members(setup: Any, payload: Any) -> None:
    queue = setup[1].queue
    for manifest in (
        {},
        {"device": "cpu", "ensemble_completed": 3, "runtime_ms": 10},
        {"device": "cuda:Test GPU", "ensemble_completed": 9, "runtime_ms": 30},
    ):
        submit(setup, payload)
        run = queue.claim(model_version="0.1-provisional")
        assert queue.finish(run, None, {"run_manifest.json": json.dumps(manifest).encode()})
    submit(setup, payload)
    stats = queue.cluster.stats()
    assert stats["computed_runs"] == 3
    assert stats["members_simulated"] == 12
    assert stats["queue_length"] == 1
    assert [row["device"] for row in stats["devices"]] == ["cpu", "cuda:Test GPU", None]
    assert [row["share"] for row in stats["devices"]] == [1 / 3, 1 / 3, 1 / 3]


def test_private_identity_never_leaks_to_public_responses(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    queue = service.queue
    assert queue.cluster.announce("CPU One", "private-instance-sentinel")
    run_id = submit(setup, payload)
    run = queue.claim(
        model_version="0.1-provisional",
        worker="private-host-sentinel",
        instance_id="private-instance-sentinel",
    )
    complete(queue, run)
    with queue.connect() as conn:
        conn.execute(
            "UPDATE runs SET client_address = %s, lease_token = %s",
            ("private-address-sentinel", "private-token-sentinel"),
        )
    for path in (
        "/v1/workers",
        "/v1/stats",
        f"/v1/runs/{run_id}",
        f"/v1/runs/{run_id}/result",
        f"/v1/runs/{run_id}/manifest",
        "/v1/runs/private-host-sentinel",
        "/v1/health",
    ):
        response = client.get(path)
        assert response.status_code in (200, 404)
        assert "private-" not in response.text
    # The error handler must not publish a connection string or database diagnostic.
    service.queue.cluster.stats = lambda: (_ for _ in ()).throw(
        psycopg.OperationalError("private-connection-sentinel")
    )
    service._cluster_cache.clear()
    response = client.get("/v1/stats")
    assert response.status_code == 503
    assert "private-" not in response.text


def test_failure_timings_for_never_started_and_legacy_rows(setup: Any, payload: Any) -> None:
    run_id = submit(setup, payload)
    with setup[1].queue.connect() as conn:
        conn.execute(
            "UPDATE runs SET state = 'failed', finished_at = created_at + interval '2 seconds'"
        )
    body = setup[0].get(f"/v1/runs/{run_id}").json()
    assert body["queue_wait_ms"] == 2000
    assert body["run_duration_ms"] == 0
    assert body["total_duration_ms"] == 2000
    with setup[1].queue.connect() as conn:
        conn.execute("UPDATE runs SET finished_at = NULL")
    body = setup[0].get(f"/v1/runs/{run_id}").json()
    assert body["total_duration_ms"] is None
    assert body["run_duration_ms"] is None


@pytest.mark.parametrize("name", ["1 GPU", "-GPU", "a" * 49, "GPU/One", "GPU\n", "ГПУ"])
def test_invalid_public_names_are_rejected(name: str) -> None:
    with pytest.raises(ValueError, match="PUBLIC_NAME"):
        Settings(worker_public_name=name)


def test_unset_public_name_has_no_hostname_fallback() -> None:
    assert (
        Settings(worker_name="private-host-sentinel", worker_public_name="").worker_public_name
        == ""
    )


def test_telemetry_cache_expires_at_five_seconds(setup: Any, monkeypatch: Any) -> None:
    client, service, _ = setup
    now = [0.0]
    monkeypatch.setattr("wildfirebg_api.service.time.monotonic", lambda: now[0])
    assert client.get("/v1/workers").json() == {"items": []}
    assert service.queue.cluster.announce("CPU One", "one")
    now[0] = 4.99
    assert client.get("/v1/workers").json() == {"items": []}
    now[0] = 5.0
    assert client.get("/v1/workers").json()["items"][0]["name"] == "CPU One"


def test_legacy_summary_backfill_is_idempotent_and_retention_safe(setup: Any, payload: Any) -> None:
    queue = setup[1].queue
    submit(setup, payload)
    complete(queue, queue.claim(model_version="0.1-provisional"), members=6, runtime=42)
    with queue.connect() as conn:
        conn.execute(
            "UPDATE runs SET summary_recorded = false, computed_members = NULL,"
            " compute_runtime_ms = NULL, computed_device = NULL"
        )
    queue.migrate()
    assert queue.cluster.stats()["members_simulated"] == 6
    queue.expire_outputs(0)
    queue.migrate()
    assert queue.cluster.stats()["members_simulated"] == 6


def test_late_old_instance_cannot_set_replacement_device(setup: Any, payload: Any) -> None:
    queue = setup[1].queue
    assert queue.cluster.announce("GPU One", "old")
    submit(setup, payload)
    run = queue.claim(model_version="0.1-provisional", instance_id="old")
    with queue.connect() as conn:
        conn.execute(
            "UPDATE worker_registry SET last_seen_at = clock_timestamp() - interval '46 seconds'"
        )
    assert queue.cluster.announce("GPU One", "new")
    complete(queue, run, device="cuda:Old GPU")
    assert queue.cluster.workers()["items"][0]["device"] is None
    assert queue.cluster.workers()["items"][0]["completed_runs"] == 1


def test_missing_device_does_not_erase_last_verified_device(setup: Any, payload: Any) -> None:
    queue = setup[1].queue
    assert queue.cluster.announce("CPU One", "one")
    submit(setup, payload)
    complete(queue, queue.claim(model_version="0.1-provisional", instance_id="one"))
    submit(setup, payload)
    assert queue.finish(
        queue.claim(model_version="0.1-provisional", instance_id="one"),
        None,
        {"run_manifest.json": b"{}"},
    )
    assert queue.cluster.workers()["items"][0]["device"] == "cpu"


def test_overflowing_runtime_is_unknown(setup: Any, payload: Any) -> None:
    queue = setup[1].queue
    submit(setup, payload)
    complete(queue, queue.claim(model_version="0.1-provisional"), runtime=10**400)
    assert queue.cluster.stats()["computed_runs"] == 1


def test_renaming_separates_history_and_median_excludes_unknowns(setup: Any, payload: Any) -> None:
    queue = setup[1].queue
    assert queue.cluster.announce("CPU One", "old")
    for runtime in (10, 30, None):
        submit(setup, payload)
        complete(
            queue, queue.claim(model_version="0.1-provisional", instance_id="old"), runtime=runtime
        )
    assert queue.cluster.announce("CPU Two", "new")
    submit(setup, payload)
    complete(queue, queue.claim(model_version="0.1-provisional", instance_id="new"), runtime=99)
    rows = queue.cluster.workers()["items"]
    assert [row["completed_runs"] for row in rows] == [3, 1]
    assert [row["median_run_ms"] for row in rows] == [20, 99]
    with queue.connect() as conn:
        conn.execute(
            "UPDATE worker_registry SET last_seen_at = clock_timestamp() - interval '7 days'"
        )
    assert queue.cluster.workers() == {"items": []}
