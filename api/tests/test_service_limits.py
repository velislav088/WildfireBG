# SPDX-License-Identifier: GPL-3.0-or-later
import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from fastapi.testclient import TestClient

from wildfirebg_api.limits import BodyLimitMiddleware
from wildfirebg_api.main import create_app
from wildfirebg_api.models import DomainError, RunRequest


def assert_empty(service: Any, engine: Any) -> None:
    with service.queue.connect() as conn:
        assert conn.execute("SELECT count(*) FROM runs").fetchone()["count"] == 0
    assert engine.requests == []


@pytest.mark.parametrize("cap", ["members", "rows", "cols", "duration"])
def test_caps_reject_before_enqueue(setup: Any, payload: Any, cap: str) -> None:
    client, service, engine = setup
    if cap == "members":
        service.settings.max_ensemble = payload["ensemble_size"] - 1
    elif cap == "duration":
        payload["max_steps"] = 3601  # 12 hours of 12 s steps under the test config, plus one
    else:
        service.settings.max_grid_cells = 3
        landscape = service.landscapes.get(payload["landscape_id"])
        # Isolate each dimension without needing a large raster fixture.
        setattr(landscape.info, "cols" if cap == "rows" else "rows", 3)
        service.landscapes.get = lambda _: landscape
    response = client.post("/v1/runs", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "limit_exceeded"
    assert_empty(service, engine)


@pytest.mark.parametrize("length", ["actual", "missing", "understated", "overstated"])
def test_body_cap_before_validation_or_enqueue(setup: Any, payload: Any, length: str) -> None:
    _, service, engine = setup
    service.settings.max_request_body_bytes = 256
    app = create_app(service.settings, queue=service.queue, engine=engine)
    body = json.dumps(payload).encode() + b" " * 256
    headers = {"content-type": "application/json", "origin": "http://localhost:5173"}
    if length != "missing":
        headers["content-length"] = str(
            {"actual": len(body), "understated": 1, "overstated": 10000}[length]
        )
    with TestClient(app) as client:
        # An iterator sends a chunked request when Content-Length is absent.
        response = client.post("/v1/runs", content=iter([body[:100], body[100:]]), headers=headers)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "limit_exceeded"
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert_empty(service, engine)


def test_body_at_cap_is_accepted(setup: Any, payload: Any) -> None:
    _, service, engine = setup
    body = json.dumps(payload).encode()
    service.settings.max_request_body_bytes = len(body)
    with TestClient(create_app(service.settings, queue=service.queue, engine=engine)) as client:
        assert (
            client.post(
                "/v1/runs", content=body, headers={"content-type": "application/json"}
            ).status_code
            == 202
        )


@pytest.mark.parametrize("trusted", [False, True])
def test_proxy_addresses_cannot_bypass_limit(setup: Any, payload: Any, trusted: bool) -> None:
    _, service, engine = setup
    service.settings.rate_limit_per_hour = 1
    service.settings.trusted_proxies = ["127.0.0.0/8"] if trusted else []
    app = create_app(service.settings, queue=service.queue, engine=engine)
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        assert (
            client.post(
                "/v1/runs", json=payload, headers={"x-forwarded-for": "198.51.100.1"}
            ).status_code
            == 202
        )
        response = client.post(
            "/v1/runs", json=payload, headers={"x-forwarded-for": "198.51.100.2"}
        )
        assert response.status_code == (202 if trusted else 429)
        # Forging the leftmost hop must not bypass a trusted Caddy's appended address.
        response = client.post(
            "/v1/runs", json=payload, headers={"x-forwarded-for": "203.0.113.99, 198.51.100.1"}
        )
        assert response.status_code == 429
        assert response.json()["error"]["code"] == "rate_limited"
        assert 0 < int(response.headers["retry-after"]) <= 3600
        if trusted:
            response = client.post(
                "/v1/runs",
                json=payload,
                headers={"x-forwarded-for": "forged-invalid-address, 198.51.100.1"},
            )
            assert response.status_code == 429


def test_external_peer_cannot_use_configured_proxy_trust(setup: Any, payload: Any) -> None:
    _, service, engine = setup
    service.settings.trusted_proxies = ["127.0.0.1", "::1"]
    service.settings.rate_limit_per_hour = 1
    with TestClient(
        create_app(service.settings, queue=service.queue, engine=engine),
        client=("203.0.113.10", 50000),
    ) as client:
        assert (
            client.post(
                "/v1/runs", json=payload, headers={"x-forwarded-for": "198.51.100.1"}
            ).status_code
            == 202
        )
        assert (
            client.post(
                "/v1/runs",
                json=payload,
                headers={"x-forwarded-for": "198.51.100.2", "x-real-ip": "198.51.100.2"},
            ).status_code
            == 429
        )


@pytest.mark.parametrize(
    "origin,allowed", [("http://localhost:5173", True), ("https://evil.example", False)]
)
def test_cors_exact_origin(setup: Any, origin: str, allowed: bool) -> None:
    client, _, _ = setup
    response = client.options(
        "/v1/runs",
        headers={
            "origin": origin,
            "access-control-request-method": "POST",
            "access-control-request-headers": "content-type",
        },
    )
    assert response.status_code == (200 if allowed else 400)
    assert response.headers.get("access-control-allow-origin") == (origin if allowed else None)


def test_caps_accept_boundary_values(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    service.settings.max_grid_cells = 4
    response = client.post("/v1/runs", json=payload | {"ensemble_size": 2000, "max_steps": 1000})
    assert response.status_code == 202
    assert engine.requests == []


def test_concurrent_submissions_share_atomic_limit(setup: Any, payload: Any) -> None:
    _, service, _ = setup
    service.settings.rate_limit_per_hour = 1
    request = RunRequest.model_validate(payload)

    def submit(_: int) -> str:
        try:
            service.submit(request, "198.51.100.50")
            return "accepted"
        except DomainError as exc:
            assert exc.status == 429
            return exc.error.code

    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(submit, range(4)))
    assert results.count("accepted") == 1
    assert results.count("rate_limited") == 3


def test_stream_cap_stops_reading_before_downstream_work() -> None:
    received = 0
    sent = []

    async def downstream(scope: Any, receive: Any, send: Any) -> None:
        pytest.fail("Oversized body reached downstream application")

    async def receive() -> Any:
        nonlocal received
        received += 1
        assert received <= 2, "Body reader consumed beyond the limit"
        return {"type": "http.request", "body": b"1234", "more_body": True}

    async def send(message: Any) -> None:
        sent.append(message)

    asyncio.run(
        BodyLimitMiddleware(downstream, max_bytes=7)(
            {"type": "http", "method": "POST", "headers": []}, receive, send
        )
    )
    assert received == 2
    assert sent[0]["status"] == 422
    assert json.loads(sent[1]["body"])["error"]["code"] == "limit_exceeded"
