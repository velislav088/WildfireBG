# SPDX-License-Identifier: GPL-3.0-or-later
"""Queue rules for workers on several machines (T-046, ADR-0019)."""

import hashlib
import json
import logging
import shutil
import threading
import time
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from conftest import FakeEngine, make_tile

from wildfirebg_api.settings import Settings
from wildfirebg_api.worker import Heartbeat, Worker


def make_worker(service: Any, engine: Any, **settings: Any) -> Worker:
    for key, value in settings.items():
        setattr(service.settings, key, value)
    return Worker(service.queue, engine, service.landscapes, service.settings)


def row(service: Any, run_id: str) -> dict:
    return service.queue.get(run_id)


def expire(service: Any, run_id: str) -> None:
    with service.queue.connect() as conn:
        conn.execute(
            "UPDATE runs SET lease_until = CURRENT_TIMESTAMP - interval '1 second' WHERE id = %s",
            (run_id,),
        )


def test_migration_is_additive_and_can_be_applied_twice(setup: Any) -> None:
    _, service, _ = setup
    service.queue.migrate()
    service.queue.migrate()
    with service.queue.connect() as conn:
        columns = {
            r["column_name"]: r
            for r in conn.execute(
                "SELECT column_name, is_nullable, column_default FROM information_schema.columns"
                " WHERE table_schema = current_schema() AND table_name = 'runs'"
            )
        }
    assert columns["attempts"]["is_nullable"] == "NO"
    assert columns["attempts"]["column_default"] == "0"
    assert columns["worker"]["is_nullable"] == "YES"


def test_claim_counts_the_attempt_and_names_the_worker(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    assert row(service, run_id)["attempts"] == 0
    claimed = service.queue.claim(
        model_version="0.1-provisional", lease_seconds=60, worker="laptop-rtx5050"
    )
    assert claimed["attempts"] == 1
    assert row(service, run_id)["worker"] == "laptop-rtx5050"


def test_internal_worker_name_and_attempts_are_not_in_responses(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    make_worker(service, engine, worker_name="homelab-gtx1660").once()
    for url in (f"/v1/runs/{run_id}", f"/v1/runs/{run_id}/result"):
        body = client.get(url).text
        assert "homelab-gtx1660" not in body
        assert "attempts" not in body
        # ADR-0025 adds an explicit public worker field; unset public identity stays null.
        assert client.get(url).json().get("worker") is None


def test_finished_log_line_names_the_worker(setup: Any, payload: Any, caplog: Any) -> None:
    client, service, engine = setup
    client.post("/v1/runs", json=payload)
    with caplog.at_level(logging.INFO, logger="wildfirebg_api.worker"):
        make_worker(service, engine, worker_name="vm-cpu").once()
    event = next(
        json.loads(r.message) for r in caplog.records if '"run_finished"' in r.getMessage()
    )
    assert event["worker"] == "vm-cpu"
    assert event["attempt"] == 1


def test_renewal_keeps_a_run_that_outlasts_its_lease(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    run = service.queue.claim(model_version="0.1-provisional", lease_seconds=0.6)
    with Heartbeat(service.queue, run, 0.6):
        time.sleep(1.8)  # three leases
        assert service.queue.requeue_expired() == 0
        assert row(service, run_id)["state"] == "running"
    assert service.queue.finish(run, error=None)


def test_a_worker_that_stops_renewing_is_requeued_after_the_lease(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    run = service.queue.claim(model_version="0.1-provisional", lease_seconds=60)
    beat = Heartbeat(service.queue, run, 60)
    with beat:
        pass  # the thread has stopped: no more renewals
    assert service.queue.requeue_expired() == 0  # the lease has not run out yet
    expire(service, run_id)
    assert service.queue.requeue_expired() == 1
    current = row(service, run_id)
    assert current["state"] == "queued"
    assert current["attempts"] == 1
    assert current["lease_token"] is None


def test_renewal_only_works_for_the_holder_and_never_revives_a_lost_lease(
    setup: Any, payload: Any
) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    first = service.queue.claim(model_version="0.1-provisional", lease_seconds=60)
    assert service.queue.renew(first, 60)
    assert not service.queue.renew({**first, "lease_token": "someone-else"}, 60)
    expire(service, run_id)
    assert not service.queue.renew(first, 60)  # already out: not revived
    service.queue.requeue_expired()
    second = service.queue.claim(model_version="0.1-provisional", lease_seconds=60)
    assert not service.queue.renew(first, 60)  # old token
    assert service.queue.renew(second, 60)


def test_a_failed_renewal_is_retried_and_does_not_stop_the_run(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    client.post("/v1/runs", json=payload)
    run = service.queue.claim(model_version="0.1-provisional", lease_seconds=60)
    calls = {"n": 0}
    real = service.queue.renew

    def flaky(r: dict, lease: float) -> bool:
        calls["n"] += 1
        if calls["n"] == 1:
            raise OSError("network down")
        return real(r, lease)

    service.queue.renew = flaky  # type: ignore[method-assign]
    with Heartbeat(service.queue, run, 0.3):
        time.sleep(0.9)
    assert calls["n"] >= 2
    assert service.queue.finish(run, error=None)


def test_an_abandoned_run_fails_after_the_attempt_limit(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    for attempt in (1, 2):
        assert (
            service.queue.claim(model_version="0.1-provisional", lease_seconds=60)["attempts"]
            == attempt
        )
        expire(service, run_id)
        assert service.queue.requeue_expired(max_attempts=3) == 1
        assert row(service, run_id)["state"] == "queued"
    assert service.queue.claim(model_version="0.1-provisional", lease_seconds=60)["attempts"] == 3
    expire(service, run_id)
    assert service.queue.requeue_expired(max_attempts=3) == 1
    failed = row(service, run_id)
    assert failed["state"] == "failed"
    assert failed["error"]["code"] == "engine_error"
    assert failed["finished_at"] is not None
    assert client.get(f"/v1/runs/{run_id}").json()["state"] == "failed"
    assert (
        service.queue.claim(model_version="0.1-provisional", lease_seconds=60) is None
    )  # nothing left to retry


def test_the_worker_uses_the_configured_attempt_limit(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    service.queue.claim(model_version="0.1-provisional", lease_seconds=60)
    expire(service, run_id)
    make_worker(service, engine, max_attempts=1).once()
    assert row(service, run_id)["state"] == "failed"


def test_claim_delay_gives_a_gpu_worker_the_first_run(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    client.post("/v1/runs", json=payload)
    assert (
        service.queue.claim(
            model_version="0.1-provisional", lease_seconds=60, worker="cpu", claim_delay_s=3
        )
        is None
    )
    gpu = service.queue.claim(
        model_version="0.1-provisional", lease_seconds=60, worker="gpu", claim_delay_s=0
    )
    assert gpu is not None
    assert row(service, gpu["id"])["worker"] == "gpu"


def test_a_run_that_waited_long_enough_goes_to_the_delayed_worker(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    with service.queue.connect() as conn:
        conn.execute(
            "UPDATE runs SET queued_at = CURRENT_TIMESTAMP - interval '5 seconds' WHERE id = %s",
            (run_id,),
        )
    assert (
        service.queue.claim(
            model_version="0.1-provisional", lease_seconds=60, worker="cpu", claim_delay_s=3
        )["id"]
        == run_id
    )


def test_a_requeued_run_is_delayed_again_from_the_requeue(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    with service.queue.connect() as conn:
        conn.execute(
            "UPDATE runs SET created_at = CURRENT_TIMESTAMP - interval '60 seconds',"
            " queued_at = CURRENT_TIMESTAMP - interval '60 seconds' WHERE id = %s",
            (run_id,),
        )
    service.queue.claim(model_version="0.1-provisional", lease_seconds=60)
    expire(service, run_id)
    assert service.queue.requeue_expired() == 1
    assert (
        service.queue.claim(
            model_version="0.1-provisional", lease_seconds=60, worker="cpu", claim_delay_s=3
        )
        is None
    )
    with service.queue.connect() as conn:
        conn.execute(
            "UPDATE runs SET queued_at = CURRENT_TIMESTAMP - interval '4 seconds' WHERE id = %s",
            (run_id,),
        )
    assert (
        service.queue.claim(
            model_version="0.1-provisional", lease_seconds=60, worker="cpu", claim_delay_s=3
        )["id"]
        == run_id
    )


def test_a_requeued_run_is_claimable_at_once_without_a_delay(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    service.queue.claim(model_version="0.1-provisional", lease_seconds=60)
    expire(service, run_id)
    service.queue.requeue_expired()
    assert (
        service.queue.claim(
            model_version="0.1-provisional", lease_seconds=60, worker="gpu", claim_delay_s=0
        )["id"]
        == run_id
    )


def test_the_migration_backfills_queued_at_on_existing_rows(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    with service.queue.connect() as conn:
        conn.execute("ALTER TABLE runs DROP COLUMN queued_at")
        conn.execute(
            "UPDATE runs SET created_at = CURRENT_TIMESTAMP - interval '2 hours' WHERE id = %s",
            (run_id,),
        )
    service.queue.migrate()
    with service.queue.connect() as conn:
        same = conn.execute(
            "SELECT queued_at = created_at AS same FROM runs WHERE id = %s", (run_id,)
        ).fetchone()
        column = conn.execute(
            "SELECT is_nullable, column_default FROM information_schema.columns"
            " WHERE table_schema = current_schema() AND table_name = 'runs'"
            " AND column_name = 'queued_at'"
        ).fetchone()
    assert same["same"]
    assert column["is_nullable"] == "NO"
    assert "CURRENT_TIMESTAMP" in column["column_default"].upper()


def test_a_worker_claims_only_landscapes_it_can_serve(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    assert (
        service.queue.claim(
            model_version="0.1-provisional", lease_seconds=60, landscapes=["kresna"]
        )
        is None
    )
    assert (
        service.queue.claim(model_version="0.1-provisional", lease_seconds=60, landscapes=[])
        is None
    )
    assert service.queue.claim(
        model_version="0.1-provisional", lease_seconds=60, landscapes=["kresna", "synthetic-01"]
    )["id"] == (run_id)


def test_two_workers_never_run_the_same_run_at_once(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    ids = {client.post("/v1/runs", json=payload).json()["id"] for _ in range(12)}
    taken: list[str] = []
    lock = threading.Lock()

    def consume(name: str) -> None:
        while run := service.queue.claim(
            model_version="0.1-provisional", lease_seconds=60, worker=name
        ):
            with lock:
                taken.append(run["id"])

    threads = [threading.Thread(target=consume, args=(n,)) for n in ("a", "b", "c")]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(taken) == sorted(ids)
    with service.queue.connect() as conn:
        assert conn.execute("SELECT max(attempts) AS n FROM runs").fetchone()["n"] == 1


def add_checked_tile(root: Path, name: str, *, corrupt: bool = False) -> Path:
    fuel = np.ones((4, 4), dtype="uint8")
    make_tile(root / name, name, "EPSG:32635", 360000, 4740000, fuel)
    tile = root / name
    manifest = json.loads((tile / "manifest.json").read_text())
    manifest["checksums"] = {
        raster: hashlib.sha256((tile / raster).read_bytes()).hexdigest()
        for raster in ("fuel.tif", "elevation.tif")
    }
    (tile / "manifest.json").write_text(json.dumps(manifest))
    if corrupt:
        with (tile / "fuel.tif").open("ab") as handle:
            handle.write(b"x")
    return tile


def test_servable_lists_verified_landscapes_and_skips_a_mismatch(setup: Any, caplog: Any) -> None:
    _, service, _ = setup
    root = service.settings.landscapes_dir
    add_checked_tile(root, "verified")
    add_checked_tile(root, "damaged", corrupt=True)
    with caplog.at_level(logging.WARNING, logger="wildfirebg_api.landscapes"):
        servable = service.landscapes.servable()
    # synthetic-01 pins its checksums, as every production manifest does.
    assert sorted(servable) == ["synthetic-01", "verified"]
    events = [json.loads(r.getMessage()) for r in caplog.records]
    assert {"event": "landscape_checksum_mismatch", "id": "damaged", "file": "fuel.tif"} in events


def test_servable_skips_a_landscape_whose_rasters_are_missing(setup: Any) -> None:
    _, service, _ = setup
    tile = add_checked_tile(service.settings.landscapes_dir, "unbuilt")
    (tile / "elevation.tif").unlink()
    assert "unbuilt" not in service.landscapes.servable()


def test_a_worker_with_a_damaged_landscape_does_not_claim_its_runs(
    setup: Any, payload: Any
) -> None:
    client, service, engine = setup
    add_checked_tile(service.settings.landscapes_dir, "damaged", corrupt=True)
    run_id = client.post("/v1/runs", json={**payload, "landscape_id": "synthetic-01"}).json()["id"]
    with service.queue.connect() as conn:
        conn.execute(
            "UPDATE runs SET request = jsonb_set(request, '{landscape_id}', '\"damaged\"')"
            " WHERE id = %s",
            (run_id,),
        )
    worker = make_worker(service, engine)
    assert not worker.once()
    assert row(service, run_id)["state"] == "queued"


def test_the_servable_list_is_refreshed_on_a_schedule(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    worker = make_worker(service, engine, landscape_refresh_s=3600)
    assert worker.servable_landscapes() == ["synthetic-01"]
    add_checked_tile(service.settings.landscapes_dir, "later")
    assert worker.servable_landscapes() == ["synthetic-01"]  # not yet
    worker.settings.landscape_refresh_s = 0.001
    time.sleep(0.01)
    assert sorted(worker.servable_landscapes()) == ["later", "synthetic-01"]


def test_a_worker_with_nothing_to_serve_claims_nothing_and_warns_once(
    setup: Any, payload: Any, caplog: Any
) -> None:
    client, service, engine = setup
    shutil.rmtree(service.settings.landscapes_dir / "synthetic-01")
    client.post("/v1/runs", json=payload)
    worker = make_worker(service, engine, landscape_refresh_s=3600)
    with caplog.at_level(logging.WARNING, logger="wildfirebg_api.worker"):
        assert not worker.once()
        assert not worker.once()
    warnings = [r for r in caplog.records if "no_servable_landscape" in r.getMessage()]
    assert len(warnings) == 1


def test_a_worker_run_end_to_end_with_the_new_rules(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    assert isinstance(engine, FakeEngine)
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    worker = make_worker(service, engine, worker_name="vm-cpu", lease_seconds=30)
    assert worker.once()
    assert client.get(f"/v1/runs/{run_id}").json()["state"] == "succeeded"
    assert row(service, run_id)["worker"] == "vm-cpu"


def write_manifest(tile: Path, **changes: Any) -> None:
    manifest = json.loads((tile / "manifest.json").read_text())
    manifest.update(changes)
    (tile / "manifest.json").write_text(json.dumps(manifest))


def test_servable_fails_closed_without_usable_checksums(setup: Any, caplog: Any) -> None:
    _, service, _ = setup
    root = service.settings.landscapes_dir
    for name, bad in (("absent", None), ("null", None), ("listed", []), ("partial", {"x": "y"})):
        tile = add_checked_tile(root, name)
        if name == "absent":
            manifest = json.loads((tile / "manifest.json").read_text())
            del manifest["checksums"]
            (tile / "manifest.json").write_text(json.dumps(manifest))
        elif name == "partial":
            write_manifest(tile, checksums={"fuel.tif": "0" * 64})
        else:
            write_manifest(tile, checksums=bad)
    with caplog.at_level(logging.WARNING, logger="wildfirebg_api.landscapes"):
        servable = service.landscapes.servable()
    assert servable == ["synthetic-01"]
    events = [json.loads(r.getMessage()) for r in caplog.records]
    missing = {e["id"] for e in events if e["event"] == "landscape_checksum_missing"}
    assert missing == {"absent", "null", "listed", "partial"}


def test_an_unbuilt_primary_copy_does_not_hide_a_verified_copy_in_an_extra_root(
    setup: Any, tmp_path: Path
) -> None:
    _, service, _ = setup
    primary = service.settings.landscapes_dir
    extra = tmp_path / "extra"
    unbuilt = add_checked_tile(primary, "kresna")
    (unbuilt / "fuel.tif").unlink()  # a committed manifest whose rasters are not built here
    add_checked_tile(extra, "kresna")
    landscapes = type(service.landscapes)(primary, [extra])
    # The API lists the first complete copy; the worker must agree with it.
    assert [item.info.id for item in landscapes.all() if item.info.id == "kresna"] == ["kresna"]
    assert "kresna" in landscapes.servable()


def test_a_damaged_first_complete_copy_is_not_replaced_by_a_later_one(
    setup: Any, tmp_path: Path
) -> None:
    _, service, _ = setup
    primary = service.settings.landscapes_dir
    extra = tmp_path / "extra"
    add_checked_tile(primary, "kresna", corrupt=True)
    add_checked_tile(extra, "kresna")
    landscapes = type(service.landscapes)(primary, [extra])
    # The API serves the first complete copy, so the worker must not claim on another one.
    assert "kresna" not in landscapes.servable()


def test_one_unreadable_landscape_does_not_stop_the_others(
    setup: Any, payload: Any, caplog: Any, monkeypatch: Any
) -> None:
    client, service, engine = setup
    root = service.settings.landscapes_dir
    add_checked_tile(root, "not-an-object")
    (root / "not-an-object" / "manifest.json").write_text("[1, 2, 3]")
    add_checked_tile(root, "garbled")
    (root / "garbled" / "manifest.json").write_text("{nope")
    add_checked_tile(root, "locked")
    real_open = Path.open

    def deny(self: Path, *args: Any, **kwargs: Any) -> Any:
        if self.parent.name == "locked" and self.name == "fuel.tif":
            raise PermissionError("denied")
        return real_open(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", deny)
    with caplog.at_level(logging.WARNING, logger="wildfirebg_api.landscapes"):
        servable = service.landscapes.servable()
    assert servable == ["synthetic-01"]
    unreadable = {
        json.loads(r.getMessage())["id"]
        for r in caplog.records
        if "landscape_unreadable" in r.getMessage() or "checksum_missing" in r.getMessage()
    }
    assert unreadable == {"not-an-object", "garbled", "locked"}
    # The worker still refreshes, claims and finishes a run on the healthy landscape.
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    assert make_worker(service, engine).once()
    assert row(service, run_id)["state"] == "succeeded"


def test_a_landscape_removed_during_the_refresh_is_left_out(setup: Any, monkeypatch: Any) -> None:
    _, service, _ = setup
    tile = add_checked_tile(service.settings.landscapes_dir, "vanishing")
    real_open = Path.open

    def vanish(self: Path, *args: Any, **kwargs: Any) -> Any:
        if self.parent.name == "vanishing" and self.name == "elevation.tif":
            raise FileNotFoundError(str(tile))
        return real_open(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", vanish)
    assert service.landscapes.servable() == ["synthetic-01"]


class SlowEngine(FakeEngine):
    """A fake engine whose run lasts longer than the lease."""

    def __init__(self, seconds: float) -> None:
        super().__init__()
        self.seconds = seconds

    def run(self, request: Any, landscape_dir: Any, out_dir: Any, max_steps: Any = None) -> Any:
        time.sleep(self.seconds)
        return super().run(request, landscape_dir, out_dir, max_steps)


class LeaseProbe(FakeEngine):
    """Records how much of the lease is left when the engine starts."""

    def __init__(self, queue: Any) -> None:
        super().__init__()
        self.queue = queue
        self.remaining: float | None = None

    def run(self, request: Any, landscape_dir: Any, out_dir: Any, max_steps: Any = None) -> Any:
        with self.queue.connect() as conn:
            found = conn.execute(
                "SELECT EXTRACT(EPOCH FROM lease_until - CURRENT_TIMESTAMP) AS left"
                " FROM runs WHERE state = 'running'"
            ).fetchone()
        self.remaining = float(found["left"])
        return super().run(request, landscape_dir, out_dir, max_steps)


def test_the_worker_renews_its_lease_while_the_engine_runs(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    worker = make_worker(service, SlowEngine(1.8), lease_seconds=0.6)  # three leases
    assert worker.once()
    finished = row(service, run_id)
    assert finished["state"] == "succeeded"
    assert finished["attempts"] == 1


def test_the_worker_claims_with_its_configured_lease(setup: Any, payload: Any) -> None:
    client, service, _ = setup
    client.post("/v1/runs", json=payload)
    probe = LeaseProbe(service.queue)
    assert make_worker(service, probe, lease_seconds=120).once()
    assert probe.remaining is not None
    assert 100 < probe.remaining <= 120


def test_the_worker_waits_its_configured_claim_delay(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    assert not make_worker(service, engine, worker_claim_delay_s=3).once()
    assert row(service, run_id)["state"] == "queued"
    assert make_worker(service, engine, worker_claim_delay_s=0).once()
    assert row(service, run_id)["state"] == "succeeded"


def test_a_requeue_and_an_abandoned_run_each_leave_a_log_line(
    setup: Any, payload: Any, caplog: Any
) -> None:
    client, service, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    with caplog.at_level(logging.WARNING, logger="wildfirebg_api.queue"):
        service.queue.claim(
            model_version="0.1-provisional", lease_seconds=60, worker="laptop-rtx5050"
        )
        expire(service, run_id)
        assert service.queue.requeue_expired(max_attempts=2) == 1
        service.queue.claim(
            model_version="0.1-provisional", lease_seconds=60, worker="homelab-gtx1660"
        )
        expire(service, run_id)
        assert service.queue.requeue_expired(max_attempts=2) == 1
    events = [
        json.loads(r.getMessage()) for r in caplog.records if r.name == "wildfirebg_api.queue"
    ]
    assert events == [
        {"event": "run_requeued", "id": run_id, "worker": "laptop-rtx5050", "attempts": 1},
        {"event": "run_abandoned", "id": run_id, "worker": "homelab-gtx1660", "attempts": 2},
    ]
    assert row(service, run_id)["state"] == "failed"


def test_a_manifest_with_cyrillic_text_is_read_as_utf8(setup: Any) -> None:
    _, service, _ = setup
    tile = add_checked_tile(service.settings.landscapes_dir, "cyrillic")
    manifest = json.loads((tile / "manifest.json").read_text(encoding="utf-8"))
    manifest["name"] = "Искър"
    (tile / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    assert "cyrillic" in service.landscapes.servable()
    assert service.landscapes.get("cyrillic").info.id == "cyrillic"


def test_an_unreadable_landscape_event_names_the_error(setup: Any, caplog: Any) -> None:
    _, service, _ = setup
    tile = add_checked_tile(service.settings.landscapes_dir, "garbled")
    (tile / "manifest.json").write_text("{not json", encoding="utf-8")
    with caplog.at_level(logging.WARNING, logger="wildfirebg_api.landscapes"):
        service.landscapes.servable()
    events = [
        json.loads(r.getMessage())
        for r in caplog.records
        if "landscape_unreadable" in r.getMessage()
    ]
    assert events == [
        {"event": "landscape_unreadable", "id": "garbled", "error": "JSONDecodeError"}
    ]


@pytest.mark.parametrize(
    "name",
    [
        "WILDFIRE_LEASE_SECONDS",
        "WILDFIRE_WORKER_CLAIM_DELAY_S",
        "WILDFIRE_LANDSCAPE_REFRESH_S",
    ],
)
@pytest.mark.parametrize("value", ["nan", "inf"])
def test_queue_settings_reject_values_that_are_not_finite(
    monkeypatch: Any, name: str, value: str
) -> None:
    monkeypatch.setenv(name, value)
    with pytest.raises(ValueError):
        Settings()
