# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from wildfirebg_api.engine import SubprocessEngine
from wildfirebg_api.worker import Worker


def stub(service: Any, exit_code: int = 0, sleep: float = 0) -> SubprocessEngine:
    # The Python executable is a portable stub executable: `python run ...` loads
    # this test script from the configured fixed cwd on both Windows and Linux.
    script = service.settings.engine_config.parent / "run"
    script.write_text(
        "import json, os, sys, time\n"
        "from pathlib import Path\n"
        "args = dict(zip(sys.argv[1::2], sys.argv[2::2]))\n"
        "out = Path(args['--out'])\n"
        "request = json.loads(Path(args['--request']).read_text())\n"
        "capture = {'argv': sys.argv[1:], 'cwd': os.getcwd(), 'env': dict(os.environ),\n"
        "           'request': request, 'empty': not any(out.iterdir())}\n"
        "(out.parent / 'capture.json').write_text(json.dumps(capture))\n"
        "print('stub diagnostic', file=sys.stderr, flush=True)\n"
        f"error = 'landscape_error' if {exit_code} == 3 else 'engine_error'\n"
        "print(json.dumps({'error': error}))\n"
        f"time.sleep({sleep})\n"
        "(out / 'burn_probability.tif').write_bytes(b'unit test output')\n"
        "(out / 'run_manifest.json').write_text(json.dumps({'request': request}))\n"
        f"sys.exit({exit_code})\n",
        encoding="utf-8",
    )
    return SubprocessEngine(
        Path(sys.executable), service.settings.engine_config, timeout_s=0.2 if sleep else 5
    )


@pytest.mark.parametrize(
    "exit_code,state,code",
    [
        (0, "succeeded", None),
        (2, "failed", "engine_error"),
        (3, "failed", "engine_error"),
        (4, "failed", "limit_exceeded"),
        (5, "failed", "engine_error"),
    ],
)
def test_stub_exit_mapping(
    setup: Any, payload: Any, caplog: Any, exit_code: int, state: str, code: str | None
) -> None:
    client, service, _ = setup
    run = client.post("/v1/runs", json=payload).json()
    engine = stub(service, exit_code)
    assert Worker(service.queue, engine, service.landscapes, service.settings).once()
    metadata = client.get(run["links"]["self"]).json()
    assert metadata["state"] == state
    assert (metadata["error"]["code"] if metadata["error"] else None) == code
    if exit_code == 2:
        assert "engine_validation_bug" in caplog.text
    if exit_code == 3:
        row = service.queue.get(run["id"])
        log = service.settings.runs_dir / row["id"] / f"{row['lease_token']}.engine.log"
        assert "landscape_error" in log.read_text()


def test_stub_timeout_kills_process(setup: Any, payload: Any, monkeypatch: Any) -> None:
    client, service, _ = setup
    engine = stub(service, sleep=10)
    processes = []
    original = subprocess.Popen

    def track(*args: Any, **kwargs: Any) -> Any:
        process = original(*args, **kwargs)
        processes.append(process)
        return process

    monkeypatch.setattr(subprocess, "Popen", track)
    run = client.post("/v1/runs", json=payload).json()
    start = time.monotonic()
    assert Worker(service.queue, engine, service.landscapes, service.settings).once()
    assert time.monotonic() - start < 5
    assert processes and processes[-1].poll() is not None
    metadata = client.get(run["links"]["self"]).json()
    assert metadata["state"] == "failed"
    assert metadata["error"]["code"] == "engine_error"


def test_cli_uses_only_configured_paths_and_generated_ids(
    setup: Any, payload: Any, monkeypatch: Any
) -> None:
    client, service, _ = setup
    monkeypatch.setenv("WILDFIRE_SECRET", "not-for-the-engine")
    run = client.post("/v1/runs", json=payload | {"seed": 42}).json()
    assert Worker(service.queue, stub(service), service.landscapes, service.settings).once()
    row = service.queue.get(run["id"])
    attempt = service.settings.runs_dir / row["id"] / row["lease_token"]
    captured = json.loads((attempt.parent / "capture.json").read_text())
    args = captured["argv"]
    assert args[::2] == ["--config", "--request", "--landscape", "--out", "--max-steps", "--device"]
    # The operator cap is the API's: 12 hours of the test config's 12 s steps (ADR-0029).
    assert args[9] == "3600"
    assert args[11] == "cpu"
    assert args[1] == str(service.settings.engine_config.resolve())
    assert args[5] == str((service.settings.landscapes_dir / "synthetic-01").resolve())
    assert args[7] == str(attempt.resolve())
    assert Path(args[3]).is_relative_to(service.settings.runs_dir.resolve())
    assert captured["empty"]
    assert captured["cwd"] == str(service.settings.engine_config.parent.resolve())
    assert "WILDFIRE_SECRET" not in captured["env"]
    assert "42.7" not in " ".join(args)
    assert captured["request"] == {
        "schema_version": 1,
        "ignition": {"row": 1, "col": 1},
        "wind": payload["wind"],
        "ensemble": {"size": 10, "seed": 42},
        "max_steps": 20,
    }
    assert "stub diagnostic" in (attempt.parent / f"{row['lease_token']}.engine.log").read_text()


def test_timeout_setting_defaults_to_120(monkeypatch: Any) -> None:
    from wildfirebg_api.settings import Settings

    monkeypatch.delenv("WILDFIRE_ENGINE_TIMEOUT_S", raising=False)
    assert Settings().engine_timeout_s == 120
    monkeypatch.setenv("WILDFIRE_ENGINE_TIMEOUT_S", "9")
    assert Settings().engine_timeout_s == 9


@pytest.mark.engine
@pytest.mark.skipif(not os.environ.get("WILDFIRE_ENGINE_BIN"), reason="Real engine is opt-in")
def test_real_cpu_engine_http_lifecycle(queue: Any, tmp_path: Path) -> None:
    import rasterio
    from fastapi.testclient import TestClient
    from pyproj import Transformer
    from rasterio.io import MemoryFile

    from wildfirebg_api.main import create_app
    from wildfirebg_api.settings import Settings

    root = Path(__file__).parents[2]
    settings = Settings(
        database_url=queue.database_url,
        environment="development",
        engine_bin=Path(os.environ["WILDFIRE_ENGINE_BIN"]),
        engine_config=root / "config/spread_model.yaml",
        runs_dir=tmp_path / "runs",
        landscapes_dir=Path(os.environ.get("WILDFIRE_LANDSCAPES_DIR", root / "sim/tests/fixtures")),
    )
    engine = SubprocessEngine(
        settings.engine_bin, settings.engine_config, settings.engine_timeout_s
    )
    app = create_app(settings, queue=queue, engine=engine)
    service = app.state.service
    with rasterio.open(settings.landscapes_dir / "landscape_small/fuel.tif") as raster:
        x, y = raster.xy(32, 32)
        lon, lat = Transformer.from_crs(raster.crs, 4326, always_xy=True).transform(x, y)
    body = {
        "landscape_id": "landscape_small",
        "ignition": {"lat": lat, "lon": lon},
        "wind": {"speed_ms": 6, "toward_deg": 225},
        "ensemble_size": 200,
        "max_steps": 400,
        "seed": 42,
    }
    with TestClient(app) as client:
        version = json.loads(subprocess.check_output([str(settings.engine_bin), "--version"]))
        assert client.get("/v1/health").json()["engine_version"] == version["engine_version"]
        # The worker reports its model before the submission, as a deployed one does (ADR-0029).
        worker = Worker(queue, engine, service.landscapes, settings)
        submitted = client.post("/v1/runs", json=body)
        assert submitted.status_code == 202, submitted.text
        run = submitted.json()
        assert worker.once()
        metadata = client.get(run["links"]["self"]).json()
        assert metadata["state"] == "succeeded", metadata
        result = client.get(run["links"]["self"] + "/result").json()
        response = client.get(result["burn_probability_url"])
        assert response.status_code == 200
        with MemoryFile(response.content) as memory, memory.open() as raster:
            assert raster.shape == (64, 64)
            assert raster.dtypes == ("float32",)
            assert raster.read(1)[32, 32] == 1

        # Real time (ADR-0029): horizon_min and horizons_min through the real engine.
        timed = {key: value for key, value in body.items() if key != "max_steps"}
        step = service.time_step_s(service.landscapes.get("landscape_small").info.cell_size_m)
        minutes = max(1, int(20 * step // 60))
        timed |= {"horizon_min": minutes, "horizons_min": [minutes]}
        submitted = client.post("/v1/runs", json=timed)
        assert submitted.status_code == 202, submitted.text
        assert worker.once()
        run_id = submitted.json()["id"]
        assert client.get(f"/v1/runs/{run_id}").json()["state"] == "succeeded"
        result = client.get(f"/v1/runs/{run_id}/result").json()
        assert result["time_step_s"] == step
        # The live model is 0.4-calibrated; 6 m/s on 30 m cells is inside its calibrated domain.
        assert result["time_basis"] == "calibrated-0.4"
        assert result["outside_calibrated_domain"] is False
        [horizon] = result["horizons"]
        assert horizon["minutes"] == minutes
        response = client.get(horizon["url"])
        assert response.status_code == 200
        with MemoryFile(response.content) as memory, memory.open() as raster:
            assert raster.shape == (64, 64)
            assert raster.read(1)[32, 32] == 1
