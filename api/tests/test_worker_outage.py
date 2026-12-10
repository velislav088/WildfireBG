# SPDX-License-Identifier: GPL-3.0-or-later
"""A worker survives a database outage without a human (T-091, ADR-0019 lease rules)."""

from typing import Any

import psycopg
import pytest

from wildfirebg_api.worker import Worker, backoff_delay, run_forever


class Outage:
    """Makes ``Queue.connect`` raise ``OperationalError`` while ``down`` is set."""

    def __init__(self, queue: Any, monkeypatch: pytest.MonkeyPatch) -> None:
        self.down = False
        real = queue.connect

        def connect() -> Any:
            if self.down:
                raise psycopg.OperationalError("connection timeout REDACTION_MARKER")
            return real()

        monkeypatch.setattr(queue, "connect", connect)


def test_backoff_doubles_to_a_cap() -> None:
    assert [backoff_delay(n) for n in range(1, 8)] == [1, 2, 4, 8, 15, 15, 15]
    assert backoff_delay(1025) == backoff_delay(10**6) == 15


def test_worker_loop_survives_database_outage_and_then_claims(
    setup: Any, payload: Any, monkeypatch: pytest.MonkeyPatch, caplog: Any
) -> None:
    client, service, engine = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    worker = Worker(service.queue, engine, service.landscapes, service.settings)
    outage = Outage(service.queue, monkeypatch)
    outage.down = True
    sleeps: list[float] = []

    def sleep(seconds: float) -> None:
        sleeps.append(seconds)
        if len(sleeps) == 7:
            outage.down = False  # the database is back

    with caplog.at_level("WARNING"):
        run_forever(worker, sleep=sleep, should_stop=lambda: len(sleeps) >= 8)
    assert sleeps[:7] == [1, 2, 4, 8, 15, 15, 15]
    assert client.get(f"/v1/runs/{run_id}").json()["state"] == "succeeded"
    assert "worker_loop_failed" in caplog.text
    assert "worker_loop_recovered" in caplog.text
    assert "REDACTION_MARKER" not in caplog.text


def test_finish_is_retried_through_an_outage_within_the_lease(
    setup: Any, payload: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, service, engine = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    sleeps: list[float] = []
    worker = Worker(
        service.queue, engine, service.landscapes, service.settings, sleep=sleeps.append
    )
    real = service.queue.finish
    calls: list[int] = []

    def flaky(*args: Any) -> bool:
        calls.append(1)
        if len(calls) < 3:
            raise psycopg.OperationalError("down")
        return real(*args)

    monkeypatch.setattr(service.queue, "finish", flaky)
    assert worker.once()
    assert sleeps == [1, 2]
    assert client.get(f"/v1/runs/{run_id}").json()["state"] == "succeeded"


def test_finish_is_abandoned_when_the_outage_outlasts_the_lease(
    setup: Any, payload: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, service, engine = setup
    service.settings.lease_seconds = 5
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    worker = Worker(
        service.queue, engine, service.landscapes, service.settings, sleep=lambda s: None
    )

    def down(*args: Any) -> bool:
        raise psycopg.OperationalError("down")

    monkeypatch.setattr(service.queue, "finish", down)
    clock = iter(range(0, 1000, 2))
    monkeypatch.setattr("wildfirebg_api.worker.time.monotonic", lambda: next(clock))
    assert worker.once()  # returns instead of raising
    with service.queue.connect() as conn:
        conn.execute("UPDATE runs SET lease_until = now() - interval '1 second'")
    assert service.queue.requeue_expired() == 1
    assert client.get(f"/v1/runs/{run_id}").json()["state"] == "queued"


def test_a_stale_finish_after_the_outage_is_not_accepted(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    client.post("/v1/runs", json=payload)
    first = service.queue.claim(model_version="0.1-provisional", lease_seconds=0)
    assert service.queue.requeue_expired() == 1
    service.queue.claim(model_version="0.1-provisional", lease_seconds=60)
    worker = Worker(service.queue, engine, service.landscapes, service.settings)
    assert worker.finish_with_retry(first, None, None, 1e12) is False


def test_public_heartbeat_resumes_after_the_outage(
    setup: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, service, engine = setup
    service.settings.worker_public_name = "Laptop"
    outage = Outage(service.queue, monkeypatch)
    outage.down = True
    worker = Worker(service.queue, engine, service.landscapes, service.settings)
    outage.down = False
    worker.announce()
    with service.queue.connect() as conn:
        names = [r["public_name"] for r in conn.execute("SELECT public_name FROM worker_registry")]
    assert names == ["Laptop"]
