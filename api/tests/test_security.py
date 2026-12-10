# SPDX-License-Identifier: GPL-3.0-or-later
"""Security behaviour of the API (T-077): client keys, flood limits, the queue cap, CSRF-style
submissions, error bodies and the retention of client addresses. See docs/security.md."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from typing import Any

import pytest
from fastapi.testclient import TestClient

from wildfirebg_api.limits import RequestRateLimitMiddleware, rate_key
from wildfirebg_api.main import create_app
from wildfirebg_api.models import DomainError, RunRequest
from wildfirebg_api.queue import FORGOTTEN_ADDRESS, QUEUE_FULL_RETRY_AFTER_S
from wildfirebg_api.settings import Settings
from wildfirebg_api.worker import Worker


def stored_address(service: Any, run_id: str) -> str:
    with service.queue.connect() as conn:
        return conn.execute("SELECT client_address FROM runs WHERE id = %s", (run_id,)).fetchone()[
            "client_address"
        ]


def proxied_app(service: Any, engine: Any, **options: Any) -> TestClient:
    """A client that reaches a fresh app through a trusted proxy on 127.0.0.1, like Caddy."""
    service.settings.trusted_proxies = ["127.0.0.0/8"]
    return TestClient(
        create_app(service.settings, queue=service.queue, engine=engine),
        client=("127.0.0.1", 50000),
        **options,
    )


@pytest.mark.parametrize(
    "address,key",
    [
        ("198.51.100.7", "198.51.100.7"),
        ("2001:db8::4", "2001:db8::/64"),
        ("2001:DB8:0:0:ffff:ffff:ffff:ffff", "2001:db8::/64"),
        ("2001:db8:0:1::4", "2001:db8:0:1::/64"),
        ("::ffff:203.0.113.9", "203.0.113.9"),
        ("unknown", "unknown"),
    ],
)
def test_rate_key_counts_an_ipv6_network_as_one_client(address: str, key: str) -> None:
    assert rate_key(address) == key


def test_ipv6_addresses_in_one_network_share_the_submission_limit(setup: Any, payload: Any) -> None:
    _, service, engine = setup
    service.settings.rate_limit_per_hour = 1
    with proxied_app(service, engine) as client:

        def submit(address: str) -> Any:
            return client.post("/v1/runs", json=payload, headers={"x-forwarded-for": address})

        first = submit("2001:db8::1")
        assert first.status_code == 202
        assert stored_address(service, first.json()["id"]) == "2001:db8::/64"
        # Rotating to another address of the same /64 does not buy a new budget.
        rotated = submit("2001:db8::ffff:1")
        assert rotated.status_code == 429
        assert rotated.json()["error"]["code"] == "rate_limited"
        assert rotated.headers["retry-after"] == "3600"
        # Another network, and an IPv4 client, are separate clients.
        assert submit("2001:db8:0:1::1").status_code == 202
        assert submit("198.51.100.1").status_code == 202
        # An IPv4-mapped address is the same client as the IPv4 address.
        assert submit("::ffff:198.51.100.1").status_code == 429


def test_queue_cap_answers_503_with_retry_after(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    service.settings.max_queued_runs = 2
    first = client.post("/v1/runs", json=payload, headers={"Idempotency-Key": "first-run"})
    assert first.status_code == 202
    assert client.post("/v1/runs", json=payload).status_code == 202

    full = client.post("/v1/runs", json=payload)
    assert full.status_code == 503
    assert full.json()["error"] == {
        "code": "service_unavailable",
        "message": "Queue is full",
        "details": {},
    }
    assert full.headers["retry-after"] == str(QUEUE_FULL_RETRY_AFTER_S)
    with service.queue.connect() as conn:
        assert conn.execute("SELECT count(*) AS n FROM runs").fetchone()["n"] == 2

    # A retry of an accepted submission is answered from its key even while the queue is full.
    replay = client.post("/v1/runs", json=payload, headers={"Idempotency-Key": "first-run"})
    assert (replay.status_code, replay.json()["id"]) == (202, first.json()["id"])

    # A claimed run leaves the queue, so there is room again.
    assert service.queue.claim(model_version="0.1-provisional") is not None
    assert client.post("/v1/runs", json=payload).status_code == 202


def test_queue_cap_holds_for_simultaneous_clients(setup: Any, payload: Any) -> None:
    """With 99 of 100 places taken, eight different clients submitting at once get one place."""
    _, service, _ = setup
    service.settings.max_queued_runs = 100
    request = RunRequest.model_validate(payload)
    service.submit(request, "198.51.100.200")
    with service.queue.connect() as conn:
        conn.execute(
            """INSERT INTO runs (id, state, request, engine_request, seed, client_address)
            SELECT 'run_' || md5(g::text), 'queued', request, engine_request, seed, client_address
            FROM runs, generate_series(1, 98) AS g"""
        )
        # A slow insert keeps each admission open for half a second after its count, so
        # without one lock for all clients every thread would count 99 and pass.
        conn.execute(
            """CREATE FUNCTION slow_insert() RETURNS trigger LANGUAGE plpgsql AS
            $$ BEGIN PERFORM pg_sleep(0.5); RETURN NEW; END $$"""
        )
        conn.execute(
            "CREATE TRIGGER slow_insert BEFORE INSERT ON runs"
            " FOR EACH ROW EXECUTE FUNCTION slow_insert()"
        )
    clients = [f"203.0.113.{number}" for number in range(1, 9)]
    start = Barrier(len(clients))

    def submit(address: str) -> str:
        start.wait()
        try:
            service.submit(request, address)
            return "accepted"
        except DomainError as exc:
            return f"{exc.status} {exc.error.code}"

    with ThreadPoolExecutor(max_workers=len(clients)) as executor:
        results = list(executor.map(submit, clients))
    assert results.count("accepted") == 1, results
    assert results.count("503 service_unavailable") == len(clients) - 1, results
    with service.queue.connect() as conn:
        queued = conn.execute("SELECT count(*) AS n FROM runs WHERE state = 'queued'").fetchone()
    assert queued["n"] == 100


def test_request_flood_gets_429_before_the_handler(setup: Any) -> None:
    _, service, engine = setup
    service.settings.request_limit_per_minute = 6  # bursts of one request, then one per 10 s
    calls = []
    with proxied_app(service, engine) as client:
        landscapes = client.app.state.service.landscapes
        real = landscapes.all
        landscapes.all = lambda: calls.append(1) or real()
        origin = {"Origin": "http://localhost:5173"}
        assert client.get("/v1/landscapes", headers=origin).status_code == 200
        limited = client.get("/v1/landscapes", headers=origin)
        assert limited.status_code == 429
        assert limited.json()["error"]["code"] == "rate_limited"
        assert 1 <= int(limited.headers["retry-after"]) <= 10
        # The browser may read the answer: CORS wraps the limiter.
        assert limited.headers["access-control-allow-origin"] == "http://localhost:5173"
        assert calls == [1]
        # Another client has its own budget; a forged hop does not escape the limited one.
        other = client.get("/v1/landscapes", headers={"x-forwarded-for": "198.51.100.9"})
        assert other.status_code == 200
        forged = client.get(
            "/v1/landscapes", headers={"x-forwarded-for": "203.0.113.1, 198.51.100.9"}
        )
        assert forged.status_code == 429


def test_request_limit_zero_turns_the_budget_off(setup: Any) -> None:
    _, service, engine = setup
    service.settings.request_limit_per_minute = 0
    with TestClient(create_app(service.settings, queue=service.queue, engine=engine)) as client:
        assert all(client.get("/v1/landscapes").status_code == 200 for _ in range(20))


def test_request_budget_refills_and_bounds_its_memory() -> None:
    now = [100.0]
    limiter = RequestRateLimitMiddleware(
        app=None, per_minute=60, trusted_proxies=[], max_clients=2, clock=lambda: now[0]
    )
    # 60 a minute: one per second on average, bursts of ten.
    assert [limiter.take("a") for _ in range(10)] == [None] * 10
    assert limiter.take("a") == 1
    now[0] += 3.5
    assert [limiter.take("a") for _ in range(3)] == [None] * 3
    assert limiter.take("a") == 1
    # A full table drops idle clients first, and lets a new client through when none is idle.
    assert limiter.take("b") is None
    assert limiter.take("c") is None
    assert len(limiter.buckets) == 2
    now[0] += 60
    assert limiter.take("d") is None
    assert set(limiter.buckets) == {"d"}


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"content-type": "text/plain"},
        {"content-type": "application/x-www-form-urlencoded"},
        {"content-type": "multipart/form-data; boundary=x"},
    ],
)
def test_submission_needs_a_json_content_type(setup: Any, payload: Any, headers: Any) -> None:
    """A cross-site form or a no-cors fetch cannot send application/json without a CORS
    preflight, which the allowlist refuses; so another site cannot submit runs through a
    visitor's browser (the CSRF row of docs/security.md)."""
    import json

    client, service, _ = setup
    response = client.post("/v1/runs", content=json.dumps(payload).encode(), headers=headers)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"
    with service.queue.connect() as conn:
        assert conn.execute("SELECT count(*) AS n FROM runs").fetchone()["n"] == 0


def test_unexpected_errors_leak_no_details(setup: Any) -> None:
    _, service, engine = setup

    def broken() -> Any:
        raise RuntimeError("secret detail at /app/private/path")

    with proxied_app(service, engine, raise_server_exceptions=False) as client:
        client.app.state.service.landscapes.all = broken
        response = client.get("/v1/landscapes")
    assert response.status_code == 500
    assert response.text == "Internal Server Error"
    assert "secret" not in response.text and "Traceback" not in response.text


def test_validation_errors_do_not_echo_the_input(setup: Any, payload: Any) -> None:
    client, _, _ = setup
    marker = "<script>alert(1)</script>"
    response = client.post("/v1/runs", json=payload | {"note": marker, "ensemble_size": marker})
    assert response.status_code == 422
    assert marker not in response.text
    assert response.json()["error"] == {
        "code": "invalid_request",
        "message": "Request failed",
        "details": {},
    }


def test_public_run_metadata_has_no_client_address(setup: Any, payload: Any) -> None:
    client, _, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    body = client.get(f"/v1/runs/{run_id}").text
    assert "client_address" not in body and "testclient" not in body


def test_finished_runs_forget_the_client_address(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    queue = service.queue
    ended_long_ago, ended_recently, old_queued, old_running = (
        client.post("/v1/runs", json=payload | {"max_steps": steps}).json()["id"]
        for steps in (1, 2, 3, 4)
    )
    with queue.connect() as conn:
        # Every run was created three days ago; the 24 hours count from when it finished.
        conn.execute("UPDATE runs SET created_at = now() - interval '3 days'")
        conn.execute(
            "UPDATE runs SET state = 'succeeded', finished_at = now() - interval '25 hours'"
            " WHERE id = %s",
            (ended_long_ago,),
        )
        conn.execute(
            "UPDATE runs SET state = 'failed', finished_at = now() - interval '23 hours'"
            " WHERE id = %s",
            (ended_recently,),
        )
        conn.execute("SELECT set_config('wildfire.worker_model_version', '0.1-provisional', true)")
        conn.execute("UPDATE runs SET state = 'running' WHERE id = %s", (old_running,))
    assert queue.forget_client_addresses(24) == 1
    assert stored_address(service, ended_long_ago) == FORGOTTEN_ADDRESS
    # A run that ended less than 24 hours ago keeps its address, however old it is; a queued
    # or running run keeps it until it finishes.
    for run_id in (ended_recently, old_queued, old_running):
        assert stored_address(service, run_id) == "testclient"
    assert queue.forget_client_addresses(24) == 0


def test_worker_sweep_forgets_addresses_and_survives_a_failure(
    setup: Any, monkeypatch: Any
) -> None:
    _, service, engine = setup
    settings = service.settings
    settings.client_address_retention_hours = 36
    calls = []
    monkeypatch.setattr(
        service.queue, "forget_client_addresses", lambda hours: calls.append(hours) or 0
    )
    worker = Worker(service.queue, engine, service.landscapes, settings)
    worker.sweep_retention()
    assert calls == [36]

    def broken(hours: float) -> int:
        raise RuntimeError("database went away")

    monkeypatch.setattr(service.queue, "forget_client_addresses", broken)
    worker._last_retention_sweep = None
    worker.sweep_retention()  # logged, not raised


@pytest.mark.parametrize(
    "name,value",
    [
        ("request_limit_per_minute", -1),
        ("max_queued_runs", 0),
        ("client_address_retention_hours", 0.5),
        ("client_address_retention_hours", float("nan")),
    ],
)
def test_settings_reject_unsafe_security_values(name: str, value: Any) -> None:
    with pytest.raises(ValueError):
        Settings(**{name: value})
