# SPDX-License-Identifier: GPL-3.0-or-later
import json
import threading
import time
from typing import Any

from wildfirebg_api.worker import RegistryHeartbeat, Worker


def test_public_heartbeat_continues_during_blocking_engine_call(
    setup: Any, payload: Any, monkeypatch: Any
) -> None:
    client, service, engine = setup
    service.settings.worker_public_name = "CPU One"
    worker = Worker(service.queue, engine, service.landscapes, service.settings)
    original = engine.run
    entered, release = threading.Event(), threading.Event()

    def blocking(request: Any, landscape_dir: Any, out_dir: Any, max_steps: Any = None) -> Any:
        entered.set()
        assert release.wait(5)
        result = original(request, landscape_dir, out_dir, max_steps)
        path = out_dir / "run_manifest.json"
        data = json.loads(path.read_text())
        path.write_text(
            json.dumps(data | {"device": "cpu", "runtime_ms": 8, "ensemble_completed": 10})
        )
        return result

    engine.run = blocking
    monkeypatch.setattr("wildfirebg_api.worker.HEARTBEAT_INTERVAL_S", 0.03)
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    with RegistryHeartbeat(worker):
        thread = threading.Thread(target=worker.once)
        thread.start()
        try:
            assert entered.wait(3)
            with service.queue.connect() as conn:
                conn.execute(
                    "UPDATE worker_registry SET last_seen_at ="
                    " clock_timestamp() - interval '60 seconds'"
                )
            deadline = time.monotonic() + 3
            while time.monotonic() < deadline:
                row = service.queue.cluster.workers()["items"][0]
                if row["state"] == "busy":
                    break
                time.sleep(0.02)
            assert row["state"] == "busy"
            assert thread.is_alive()
        finally:
            release.set()
            thread.join(5)
        assert not thread.is_alive()
    assert client.get(f"/v1/runs/{run_id}").json()["worker"] == "CPU One"
    assert service.queue.cluster.stats()["members_simulated"] == 10


def test_unnamed_worker_computes_without_public_registration(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    worker = Worker(service.queue, engine, service.landscapes, service.settings)
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    assert worker.once()
    assert client.get(f"/v1/runs/{run_id}").json()["worker"] is None
    assert service.queue.cluster.workers() == {"items": []}
