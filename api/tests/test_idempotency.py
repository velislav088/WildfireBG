# SPDX-License-Identifier: GPL-3.0-or-later
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest

from wildfirebg_api.models import RunRequest
from wildfirebg_api.worker import Worker


def test_repeated_key_returns_same_run_and_executes_once(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    headers = {"Idempotency-Key": "retry-one"}
    first = client.post("/v1/runs", json=payload, headers=headers)
    repeated = client.post("/v1/runs", json=payload, headers=headers)
    assert first.status_code == repeated.status_code == 202
    assert first.json() == repeated.json()
    worker = Worker(service.queue, engine, service.landscapes, service.settings)
    assert worker.once()
    assert not worker.once()
    assert len(engine.requests) == 1
    finished = client.post("/v1/runs", json=payload, headers=headers)
    assert finished.status_code == 202
    assert finished.json()["id"] == first.json()["id"]
    assert finished.json()["state"] == "succeeded"
    assert not worker.once()


def test_conflicting_payload_uses_existing_error_and_does_not_enqueue(
    setup: Any, payload: Any
) -> None:
    client, service, _ = setup
    headers = {"Idempotency-Key": "conflict"}
    first = client.post("/v1/runs", json=payload, headers=headers)
    conflict = client.post("/v1/runs", json=payload | {"max_steps": 21}, headers=headers)
    assert first.status_code == 202
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "invalid_request"
    assert service.queue.claim(model_version="0.1-provisional")["id"] == first.json()["id"]
    assert service.queue.claim(model_version="0.1-provisional") is None


def test_retries_do_not_charge_rate_limit_or_revalidate_landscape(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    service.settings.rate_limit_per_hour = 1
    headers = {"Idempotency-Key": "last-slot"}
    first = client.post("/v1/runs", json=payload, headers=headers)
    assert first.status_code == 202
    # A retry is still valid even if the tile is subsequently offline.
    service.landscapes.roots = []
    repeated = client.post("/v1/runs", json=payload, headers=headers)
    assert repeated.status_code == 202
    assert repeated.json() == first.json()


def test_concurrent_retries_create_one_run(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    service.settings.rate_limit_per_hour = 1

    def submit(_: int) -> Any:
        return client.post("/v1/runs", json=payload, headers={"Idempotency-Key": "parallel"})

    with ThreadPoolExecutor(max_workers=6) as pool:
        responses = list(pool.map(submit, range(6)))
    assert [response.status_code for response in responses] == [202] * 6
    assert len({response.json()["id"] for response in responses}) == 1
    assert len({response.json()["seed"] for response in responses}) == 1
    worker = Worker(service.queue, engine, service.landscapes, service.settings)
    assert worker.once()
    assert not worker.once()


def test_expired_key_creates_a_new_run_without_extending_on_replay(
    setup: Any, payload: Any
) -> None:
    client, service, _ = setup
    headers = {"Idempotency-Key": "expires"}
    first = client.post("/v1/runs", json=payload, headers=headers)
    with service.queue.connect() as conn:
        original = conn.execute("SELECT expires_at FROM run_idempotency_keys").fetchone()
    assert client.post("/v1/runs", json=payload, headers=headers).json() == first.json()
    with service.queue.connect() as conn:
        assert conn.execute("SELECT expires_at FROM run_idempotency_keys").fetchone() == original
        conn.execute(
            "UPDATE run_idempotency_keys SET expires_at = clock_timestamp() - interval '1 second'"
        )
    second = client.post("/v1/runs", json=payload | {"max_steps": 21}, headers=headers)
    assert second.status_code == 202
    assert second.json()["id"] != first.json()["id"]
    with service.queue.connect() as conn:
        assert conn.execute("SELECT count(*) AS n FROM run_idempotency_keys").fetchone()["n"] == 1


def test_rejected_submission_does_not_reserve_key(setup: Any, payload: Any) -> None:
    client, _, _ = setup
    headers = {"Idempotency-Key": "not-reserved"}
    rejected = client.post("/v1/runs", json=payload | {"landscape_id": "missing"}, headers=headers)
    assert rejected.status_code == 404
    assert client.post("/v1/runs", json=payload, headers=headers).status_code == 202


def test_key_identity_is_global_and_case_sensitive(setup: Any, payload: Any) -> None:
    _, service, engine = setup
    first = service.submit(service_request(payload), "client-a", idempotency_key="Same-Key")
    retry = service.submit(service_request(payload), "client-b", idempotency_key="Same-Key")
    other = service.submit(service_request(payload), "client-b", idempotency_key="same-key")
    assert first.id == retry.id
    assert first.seed == retry.seed
    assert first.id != other.id
    assert engine.requests == []


def service_request(payload: Any) -> RunRequest:
    return RunRequest.model_validate(payload)


@pytest.mark.parametrize("key", ["", "contains space", "x" * 129, "tab\there"])
def test_invalid_key_is_rejected_without_enqueue(setup: Any, payload: Any, key: str) -> None:
    client, service, _ = setup
    response = client.post("/v1/runs", json=payload, headers={"Idempotency-Key": key})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"
    assert service.queue.claim(model_version="0.1-provisional") is None


def test_duplicate_key_headers_are_rejected(setup: Any, payload: Any) -> None:
    client, _, _ = setup
    response = client.post(
        "/v1/runs", json=payload, headers=[("Idempotency-Key", "a"), ("Idempotency-Key", "b")]
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"


def test_without_key_each_request_is_new(setup: Any, payload: Any) -> None:
    client, _, _ = setup
    assert (
        client.post("/v1/runs", json=payload).json()["id"]
        != client.post("/v1/runs", json=payload).json()["id"]
    )


def test_idempotency_header_is_allowed_by_cors_and_documented(setup: Any) -> None:
    client, _, _ = setup
    response = client.options(
        "/v1/runs",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Idempotency-Key, Content-Type",
        },
    )
    assert response.status_code == 200
    operation = client.get("/openapi.json").json()["paths"]["/v1/runs"]["post"]
    assert any(
        p["name"] == "Idempotency-Key" and p["in"] == "header" for p in operation["parameters"]
    )


def test_conflicting_concurrent_submissions_leave_one_run(setup: Any, payload: Any) -> None:
    client, service, _ = setup

    def submit(steps: int) -> Any:
        return client.post(
            "/v1/runs",
            json=payload | {"max_steps": steps},
            headers={"Idempotency-Key": "conflict-race"},
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(submit, [20, 21]))
    assert sorted(response.status_code for response in responses) == [202, 409]
    assert service.queue.claim(model_version="0.1-provisional") is not None
    assert service.queue.claim(model_version="0.1-provisional") is None


def test_rate_rejection_rolls_back_reservation(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    service.settings.rate_limit_per_hour = 0
    headers = {"Idempotency-Key": "rate-rollback"}
    response = client.post("/v1/runs", json=payload, headers=headers)
    assert response.status_code == 429
    with service.queue.connect() as conn:
        assert conn.execute("SELECT count(*) AS n FROM run_idempotency_keys").fetchone()["n"] == 0
        assert conn.execute("SELECT count(*) AS n FROM runs").fetchone()["n"] == 0
    service.settings.rate_limit_per_hour = 1
    assert (
        client.post("/v1/runs", json=payload | {"max_steps": 21}, headers=headers).status_code
        == 202
    )


def test_null_seed_normalization_and_header_length_boundary(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    headers = {"Idempotency-Key": "x" * 128}
    first = client.post("/v1/runs", json=payload, headers=headers)
    repeated = client.post("/v1/runs", json=payload | {"seed": None}, headers=headers)
    assert first.status_code == repeated.status_code == 202
    assert repeated.json() == first.json()
    with service.queue.connect() as conn:
        row = conn.execute("""SELECT i.key_digest,
            extract(epoch from i.expires_at - r.created_at) AS ttl
            FROM run_idempotency_keys i JOIN runs r ON r.id = i.run_id""").fetchone()
    assert len(row["key_digest"]) == 64 and row["key_digest"] != "x" * 128
    assert 86400 <= row["ttl"] < 86402


def test_failed_run_is_replayed_without_reexecution(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    engine.exit_code = 5
    headers = {"Idempotency-Key": "failed-run"}
    first = client.post("/v1/runs", json=payload, headers=headers)
    worker = Worker(service.queue, engine, service.landscapes, service.settings)
    assert worker.once()
    repeated = client.post("/v1/runs", json=payload, headers=headers)
    assert repeated.json()["id"] == first.json()["id"]
    assert repeated.json()["state"] == "failed"
    assert not worker.once()
    assert len(engine.requests) == 1


def test_migration_upgrades_existing_runs_and_is_repeatable(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    first = client.post("/v1/runs", json=payload).json()
    # The per-test schema emulates an existing 0001-only installation.
    with service.queue.connect() as conn:
        conn.execute("DROP TABLE run_idempotency_keys")
    service.queue.migrate()
    service.queue.migrate()
    assert service.queue.get(first["id"])["state"] == "queued"
    headers = {"Idempotency-Key": "after-upgrade"}
    keyed = client.post("/v1/runs", json=payload, headers=headers)
    assert keyed.status_code == 202
    assert client.post("/v1/runs", json=payload, headers=headers).json() == keyed.json()


def test_reservation_failure_rolls_back_the_run(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    with service.queue.connect() as conn:
        conn.execute("ALTER TABLE run_idempotency_keys ADD CONSTRAINT reject_test CHECK (false)")
    response = client.post("/v1/runs", json=payload, headers={"Idempotency-Key": "atomic"})
    assert response.status_code == 503
    with service.queue.connect() as conn:
        assert conn.execute("SELECT count(*) AS n FROM runs").fetchone()["n"] == 0
        conn.execute("ALTER TABLE run_idempotency_keys DROP CONSTRAINT reject_test")
    assert (
        client.post("/v1/runs", json=payload, headers={"Idempotency-Key": "atomic"}).status_code
        == 202
    )
