# SPDX-License-Identifier: GPL-3.0-or-later
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier
from typing import Any

import pytest

from wildfirebg_api.worker import Worker


def test_two_concurrent_claimers_claim_each_run_once(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    ids = {client.post("/v1/runs", json=payload).json()["id"] for _ in range(10)}
    barrier = Barrier(2)

    def consume() -> Any:
        barrier.wait()
        claimed = []
        while run := service.queue.claim(model_version="0.1-provisional", lease_seconds=60):
            claimed.append(run["id"])
        return claimed

    with ThreadPoolExecutor(2) as pool:
        a = pool.submit(consume)
        b = pool.submit(consume)
        claimed = a.result() + b.result()
    assert set(claimed) == ids
    assert len(claimed) == len(ids)


def test_expired_lease_requeues_and_stale_worker_cannot_finish(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    first = service.queue.claim(model_version="0.1-provisional", lease_seconds=0)
    assert first["id"] == run_id
    assert service.queue.requeue_expired() == 1
    assert client.get(f"/v1/runs/{run_id}").json()["state"] == "queued"
    second = service.queue.claim(model_version="0.1-provisional", lease_seconds=60)
    assert first["lease_token"] != second["lease_token"]
    assert not service.queue.finish(first, error=None)
    assert service.queue.finish(second, error=None)


@pytest.mark.parametrize(
    "exit_code,timeout,code",
    [
        (2, False, "engine_error"),
        (3, False, "engine_error"),
        (4, False, "limit_exceeded"),
        (5, False, "engine_error"),
        (99, False, "engine_error"),
        (0, True, "engine_error"),
    ],
)
def test_fake_engine_errors(
    setup: Any, payload: Any, exit_code: Any, timeout: Any, code: Any
) -> None:
    client, service, engine = setup
    engine.exit_code = exit_code
    engine.timeout = timeout
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    assert Worker(service.queue, engine, service.landscapes, service.settings).once()
    run = client.get(f"/v1/runs/{run_id}").json()
    assert run["state"] == "failed"
    assert run["error"]["code"] == code


def test_rate_limit_window_and_per_client(setup: Any, payload: Any) -> None:
    _, service, _ = setup
    service.settings.rate_limit_per_hour = 1
    from wildfirebg_api.models import RunRequest

    request = RunRequest.model_validate(payload)
    service.submit(request, "client-a")
    service.submit(request, "client-b")
    with service.queue.connect() as conn:
        conn.execute("UPDATE runs SET created_at = %s", (datetime.now(UTC) - timedelta(hours=2),))
    service.submit(request, "client-a")
