# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the deployed role in a scratch database on the API test cluster."""

import os
import subprocess
import time
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import numpy as np
import psycopg
import pytest
from conftest import FakeEngine, make_tile, postgres_binary
from psycopg import sql
from psycopg.conninfo import make_conninfo

from wildfirebg_api.engine import EngineResult
from wildfirebg_api.landscapes import Landscapes
from wildfirebg_api.queue import Queue
from wildfirebg_api.settings import Settings
from wildfirebg_api.worker import Worker

ROLE_SQL = Path(__file__).resolve().parents[2] / "deploy/sql/worker_role.sql"
ROLE_NAME = "wildfire_worker"


@pytest.fixture
def worker_database(request: pytest.FixtureRequest) -> Iterator[tuple[Queue, Queue]]:
    if not os.environ.get("WILDFIRE_TEST_DATABASE_URL") and postgres_binary("initdb") is None:
        pytest.skip("Set WILDFIRE_TEST_DATABASE_URL or install PostgreSQL test binaries")
    psql = postgres_binary("psql")
    if psql is None:
        pytest.skip("psql is required to apply the worker role")

    admin_url = request.getfixturevalue("database_url")
    database = "worker_test_" + uuid4().hex
    database_name = sql.Identifier(database)
    owner = Queue(make_conninfo(admin_url, dbname=database, options="-c search_path=public"))
    with psycopg.connect(admin_url, autocommit=True) as admin:
        # A role is shared by the entire cluster even though the test tables are isolated.
        admin.execute("SELECT pg_advisory_lock(hashtext('wildfire_worker role test'))")
        if admin.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (ROLE_NAME,)).fetchone():
            pytest.fail("Use a disposable test cluster without an existing wildfire_worker role")
        admin.execute(sql.SQL("CREATE DATABASE {}").format(database_name))
        try:
            owner.migrate()
            assert ROLE_SQL.is_file()
            for password in (uuid4().hex, uuid4().hex + "'"):
                result = subprocess.run(
                    [
                        str(psql),
                        "-X",
                        "-w",
                        "-d",
                        owner.database_url,
                        "-v",
                        f"worker_password={password}",
                        "-f",
                        str(ROLE_SQL),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                assert result.returncode == 0, result.stderr.replace(password, "[redacted]")
            yield owner, Queue(make_conninfo(owner.database_url, user=ROLE_NAME, password=password))
        finally:
            admin.execute(sql.SQL("DROP DATABASE {}").format(database_name))
            admin.execute("DROP ROLE IF EXISTS wildfire_worker")


class HeartbeatProbe(FakeEngine):
    def __init__(self, queue: Queue, run_id: str) -> None:
        super().__init__()
        self.queue = queue
        self.run_id = run_id
        self.renewed = False

    def run(
        self, request: dict, landscape_dir: Path, out_dir: Path, max_steps: int | None = None
    ) -> EngineResult:
        initial_lease = self.queue.get(self.run_id)["lease_until"]
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if self.queue.get(self.run_id)["lease_until"] > initial_lease:
                self.renewed = True
                break
            time.sleep(0.05)
        return super().run(request, landscape_dir, out_dir, max_steps)


def test_worker_role_processes_and_expires_runs(
    worker_database: tuple[Queue, Queue], tmp_path: Path
) -> None:
    owner, worker_queue = worker_database
    config = tmp_path / "model.yaml"
    config.write_text(
        "schema_version: 1\nmodel_version: 0.1-provisional\ntime_step_s: 12\n", encoding="utf-8"
    )
    landscapes = tmp_path / "landscapes"
    make_tile(
        landscapes / "synthetic-01",
        "Test tile",
        "EPSG:32635",
        350000,
        4740000,
        np.ones((4, 4), dtype="uint8"),
    )
    request = {"landscape_id": "synthetic-01", "ensemble_size": 1}
    pin = {"model_version": "0.1-provisional"}
    expired_id = owner.submit(request, {}, 1, "test", 10, **pin)["id"]
    assert owner.finish(
        owner.claim(model_version="0.1-provisional"), None, {"run_manifest.json": b"old output"}
    )
    with owner.connect() as conn:
        conn.execute(
            "UPDATE runs SET finished_at = now() - interval '2 hours' WHERE id = %s",
            (expired_id,),
        )
    run_id = owner.submit(request, {}, 2, "test", 10, idempotency_key="test-key", **pin)["id"]
    settings = Settings(
        database_url=worker_queue.database_url,
        landscapes_dir=landscapes,
        runs_dir=tmp_path / "runs",
        lease_seconds=6,
        output_retention_hours=1,
        worker_name="laptop-rtx5050",
        worker_claim_delay_s=0,
        engine_config=config,
    )
    engine = HeartbeatProbe(owner, run_id)
    worker = Worker(worker_queue, engine, Landscapes(landscapes), settings)
    # The limited login records the worker's model and landscapes; the API reads them (ADR-0029).
    assert owner.capable_worker_seen("0.1-provisional", "synthetic-01")
    assert worker.once()
    assert engine.renewed
    finished = owner.get(run_id)
    assert (finished["state"], finished["worker"], finished["attempts"]) == (
        "succeeded",
        "laptop-rtx5050",
        1,
    )
    assert owner.has_output(run_id, "burn_probability.tif")
    assert owner.has_output(run_id, "run_manifest.json")
    assert owner.get(expired_id)["state"] == "expired"
    assert not owner.has_output(expired_id, "run_manifest.json")

    with worker_queue.connect() as conn:
        assert conn.execute("SELECT current_user").fetchone()["current_user"] == ROLE_NAME
    # The role claims with a delay and requeues an expired run, which both use queued_at.
    requeued_id = owner.submit(request, {}, 3, "test", 10, **pin)["id"]
    assert (
        worker_queue.claim(model_version="0.1-provisional", lease_seconds=60, claim_delay_s=3)
        is None
    )
    assert (
        worker_queue.claim(model_version="0.1-provisional", lease_seconds=0.01, claim_delay_s=0)[
            "id"
        ]
        == requeued_id
    )
    time.sleep(0.1)
    assert worker_queue.requeue_expired() == 1
    assert (
        worker_queue.claim(model_version="0.1-provisional", lease_seconds=60, claim_delay_s=3)
        is None
    )
    assert (
        worker_queue.claim(model_version="0.1-provisional", lease_seconds=60, claim_delay_s=0)["id"]
        == requeued_id
    )
    denied = (
        "INSERT INTO runs (id, state, request, engine_request, seed, client_address)"
        " VALUES ('denied', 'queued', '{}', '{}', 1, 'test')",
        "DELETE FROM runs",
        "SELECT * FROM run_idempotency_keys",
        "INSERT INTO run_idempotency_keys (key_digest, run_id)"
        " SELECT 'denied', id FROM runs LIMIT 1",
        "UPDATE run_idempotency_keys SET expires_at = now()",
        "DELETE FROM run_idempotency_keys",
        "SELECT content FROM run_outputs",
        "CREATE TABLE public.denied (id int)",
        "ALTER TABLE runs ADD COLUMN denied int",
        "DROP TABLE run_outputs",
        "DROP TABLE run_idempotency_keys",
        "DROP SCHEMA public CASCADE",
    )
    for statement in denied:
        with pytest.raises(psycopg.errors.InsufficientPrivilege), worker_queue.connect() as conn:
            conn.execute(statement)


def test_worker_role_can_forget_client_addresses(worker_database: tuple[Queue, Queue]) -> None:
    """The retention sweep runs on workers, so the limited login must be able to do it (T-077)."""
    owner, worker_queue = worker_database
    run_id = owner.submit({"landscape_id": "synthetic-01"}, {}, 1, "198.51.100.1", 10)["id"]
    with owner.connect() as conn:
        conn.execute(
            "UPDATE runs SET state = 'failed', created_at = now() - interval '2 days',"
            " finished_at = now() - interval '2 days' WHERE id = %s",
            (run_id,),
        )
    assert worker_queue.forget_client_addresses(24) == 1
    assert owner.get(run_id)["client_address"] == "forgotten"
