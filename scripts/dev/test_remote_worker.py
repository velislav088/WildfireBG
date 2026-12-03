# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import importlib
import json
from pathlib import Path
from types import ModuleType

import psycopg
import pytest


@pytest.fixture
def launcher(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]))
    return importlib.import_module("scripts.dev.remote_worker")


def test_worker_env_parses_quoted_paths_and_encoded_password(
    launcher: ModuleType, tmp_path: Path
) -> None:
    config = tmp_path / ".env.worker"
    uri = "postgresql://wildfire_worker:EXAMPLE%3D%23@tailnet-host.example.invalid/wildfire"
    config.write_text(
        f'\ufeff# local settings\nWILDFIRE_DATABASE_URL = "{uri}"\n'
        'WILDFIRE_LANDSCAPES_DIR = "data/worker landscapes"\n',
        encoding="utf-8",
    )
    settings = launcher.read_config(config)
    assert settings["WILDFIRE_DATABASE_URL"] == uri
    assert settings["WILDFIRE_LANDSCAPES_DIR"] == "data/worker landscapes"


@pytest.mark.parametrize(
    "assignment",
    [
        "WILDFIRE_DATABASE_URL='REDACTION_MARKER",
        "WILDFIRE_DATABASE_URL=postgresql://REDACTION_MARKER",
        "WILDFIRE_DATABASE_URL=postgresql://owner:REDACTION_MARKER@host.example.invalid/db",
    ],
)
def test_config_errors_omit_input(
    launcher: ModuleType, tmp_path: Path, assignment: str
) -> None:
    config = tmp_path / ".env.worker"
    config.write_text(assignment, encoding="utf-8")
    with pytest.raises(launcher.DemoError) as error:
        launcher.read_config(config)
    assert "REDACTION_MARKER" not in str(error.value)


def test_worker_errors_omit_database_details(
    launcher: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fail() -> None:
        raise psycopg.OperationalError("test error containing REDACTION_MARKER")

    monkeypatch.setattr("wildfirebg_api.worker.main", fail)
    assert launcher.serve() == 1
    captured = capsys.readouterr()
    assert "OperationalError" in captured.err
    assert "REDACTION_MARKER" not in captured.out + captured.err


def test_landscape_gate_uses_the_pins_and_rejects_a_damaged_raster(
    launcher: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(launcher, "ROOT", tmp_path)
    landscapes = tmp_path / "tiles"
    checksums = {
        name: hashlib.sha256(name.encode()).hexdigest()
        for name in ("elevation.tif", "fuel.tif")
    }
    manifest = json.dumps({"checksums": checksums})
    for landscape, parent in (("synthetic-01", "synthetic"), ("kresna", "landscapes")):
        pin = tmp_path / "data" / parent / landscape / "manifest.json"
        pin.parent.mkdir(parents=True)
        pin.write_text(manifest, encoding="utf-8")
        tile = landscapes / landscape
        tile.mkdir(parents=True)
        (tile / "manifest.json").write_text(manifest, encoding="utf-8")
        for raster in checksums:
            (tile / raster).write_bytes(raster.encode())
    launcher.verify_landscapes(landscapes)
    (landscapes / "kresna/fuel.tif").write_bytes(b"corrupt")
    with pytest.raises(
        launcher.DemoError, match="checksum verification failed for kresna"
    ):
        launcher.verify_landscapes(landscapes)


def test_supervisor_restarts_the_worker_after_an_exit(
    launcher: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    runs: list[int] = []
    monkeypatch.setattr(launcher, "serve", lambda: runs.append(1) or 1)
    sleeps: list[float] = []
    assert launcher.serve_forever(sleeps.append, lambda: len(runs) >= 3) == 0
    assert len(runs) == 3
    assert sleeps == [launcher.RESTART_DELAY_S] * 3


def test_remove_task_treats_a_missing_task_as_success(
    launcher: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = launcher.REMOVE_TASK
    # The existence check comes first and exits 0; other errors still stop the script.
    assert script.index("Get-ScheduledTask") < script.index("Unregister-ScheduledTask")
    assert "not installed" in script and "exit 0" in script
    assert "$ErrorActionPreference = 'Stop'" in script
