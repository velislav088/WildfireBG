# SPDX-License-Identifier: GPL-3.0-or-later
"""The rollout fence of ADR-0029: a worker computes only runs accepted for its own model."""

from pathlib import Path
from typing import Any

import psycopg
import pytest

from wildfirebg_api.model_version import read_model_version

REPOSITORY_CONFIG = Path(__file__).resolve().parents[2] / "config" / "spread_model.yaml"


def test_read_model_version_returns_value(tmp_path: Path) -> None:
    config = tmp_path / "model.yaml"
    config.write_text('schema_version: 1\nmodel_version: "0.3-provisional"\n', encoding="utf-8")
    assert read_model_version(config) == "0.3-provisional"


@pytest.mark.parametrize(
    "body", ["schema_version: 1\n", 'model_version: ""\n', "model_version: 3\n"]
)
def test_read_model_version_rejects_missing(tmp_path: Path, body: str) -> None:
    config = tmp_path / "model.yaml"
    config.write_text(body, encoding="utf-8")
    with pytest.raises(ValueError, match="model_version missing in model.yaml"):
        read_model_version(config)


def test_repository_config_has_model_version() -> None:
    assert read_model_version(REPOSITORY_CONFIG)


def submit(queue: Any, model_version: str | None = None) -> str:
    request = {"landscape_id": "synthetic-01", "max_steps": 20}
    row = queue.submit(
        request, {"schema_version": 1}, 7, "203.0.113.9", 1000, model_version=model_version
    )
    return row["id"]


def state(queue: Any, run_id: str) -> str:
    return queue.get(run_id)["state"]


def test_claim_by_matching_worker(queue: Any) -> None:
    run_id = submit(queue, "m1")
    claimed = queue.claim(model_version="m1")
    assert claimed is not None and claimed["id"] == run_id
    assert state(queue, run_id) == "running"


def test_claim_skips_runs_for_other_models(queue: Any) -> None:
    older = submit(queue, "m0")
    newer = submit(queue, "m1")
    claimed = queue.claim(model_version="m1")
    assert claimed is not None and claimed["id"] == newer
    assert state(queue, older) == "queued"
    assert queue.claim(model_version="m1") is None


def test_claim_without_declared_version_is_refused(queue: Any) -> None:
    run_id = submit(queue, "m1")
    with queue.connect() as conn, pytest.raises(psycopg.Error) as caught:
        conn.execute("UPDATE runs SET state = 'running' WHERE id = %s", (run_id,))
    assert caught.value.sqlstate == "WF001"
    assert state(queue, run_id) == "queued"


def test_claim_with_another_declared_version_is_refused(queue: Any) -> None:
    run_id = submit(queue, "m1")
    with queue.connect() as conn, pytest.raises(psycopg.Error) as caught:
        conn.execute("SELECT set_config('wildfire.worker_model_version', 'm0', true)")
        conn.execute("UPDATE runs SET state = 'running' WHERE id = %s", (run_id,))
    assert caught.value.sqlstate == "WF001"


def test_claim_without_version_takes_only_legacy_runs(queue: Any) -> None:
    pinned = submit(queue, "m1")
    assert queue.claim() is None
    assert state(queue, pinned) == "queued"


def test_legacy_run_claimable_by_any_worker(queue: Any) -> None:
    first = submit(queue)
    second = submit(queue)
    assert queue.claim(model_version="m1")["id"] == first
    assert queue.claim()["id"] == second


def test_migration_runs_twice(queue: Any) -> None:
    queue.migrate()
    queue.migrate()
    run_id = submit(queue, "m1")
    assert queue.claim(model_version="m1")["id"] == run_id
