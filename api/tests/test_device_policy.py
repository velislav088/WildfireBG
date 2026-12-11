# SPDX-License-Identifier: GPL-3.0-or-later
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from wildfirebg_api.engine import SubprocessEngine
from wildfirebg_api.settings import Settings
from wildfirebg_api.worker import Worker


def device_stub(
    service: Any,
    policy: str,
    failure: str = "none",
    *,
    timeout: float = 5,
    delay: float = 0,
    failure_exit: int = 5,
) -> SubprocessEngine:
    messages = {
        "no_device": "cuda: no CUDA device found",
        "no_build": "cuda: this engine was built without CUDA support (configure with CUDA)",
        "memory": "cuda: not enough device memory for one ensemble member",
        "unrelated": "internal error: unrelated failure",
        "malformed": "not JSON",
        "none": "",
    }
    script = service.settings.engine_config.parent / "run"
    script.write_text(
        "# SPDX-License-Identifier: GPL-3.0-or-later\n"
        "import json, sys, time\nfrom pathlib import Path\n"
        "args = dict(zip(sys.argv[1::2], sys.argv[2::2]))\n"
        "device = args.get('--device', 'missing')\n"
        "out = Path(args['--out'])\n"
        "calls = out.parent / 'devices.json'\n"
        "seen = json.loads(calls.read_text()) if calls.exists() else []\n"
        "calls.write_text(json.dumps(seen + [device]))\n"
        f"time.sleep({delay})\n"
        f"if device == 'cuda' and {failure!r} != 'none':\n"
        f"    message = {messages[failure]!r}\n"
        "    print(message, file=sys.stderr)\n"
        "    print(message if message == 'not JSON' else json.dumps(\n"
        f"        {{'error': 'engine_error', 'message': message, 'exit_code': {failure_exit}}}))\n"
        f"    sys.exit({failure_exit})\n"
        "(out / 'burn_probability.tif').write_bytes(b'stub TIFF')\n"
        "(out / 'run_manifest.json').write_text(json.dumps(\n"
        "    {'device': 'cuda:Stub GPU' if device == 'cuda' else device}))\n"
        "print(json.dumps({'status': 'succeeded'}))\n",
        encoding="utf-8",
    )
    return SubprocessEngine(
        Path(sys.executable), service.settings.engine_config, timeout_s=timeout, device=policy
    )


def finish(setup: Any, payload: Any, engine: SubprocessEngine) -> tuple[dict, Path]:
    client, service, _ = setup
    submitted = client.post("/v1/runs", json=payload).json()
    assert Worker(service.queue, engine, service.landscapes, service.settings).once()
    row = service.queue.get(submitted["id"])
    path = service.settings.runs_dir / row["id"] / row["lease_token"]
    return client.get(submitted["links"]["self"]).json(), path


@pytest.mark.parametrize("policy", ["cpu", "cuda", "auto"])
def test_device_setting_defaults_and_environment(monkeypatch: Any, policy: str) -> None:
    monkeypatch.delenv("WILDFIRE_ENGINE_DEVICE", raising=False)
    assert Settings().engine_device == "cpu"
    monkeypatch.setenv("WILDFIRE_ENGINE_DEVICE", policy)
    assert Settings().engine_device == policy


@pytest.mark.parametrize("policy", ["gpu", "CUDA", ""])
def test_invalid_device_policy_is_rejected(monkeypatch: Any, policy: str, tmp_path: Path) -> None:
    monkeypatch.setenv("WILDFIRE_ENGINE_DEVICE", policy)
    with pytest.raises(ValueError, match="WILDFIRE_ENGINE_DEVICE"):
        Settings()
    with pytest.raises(ValueError, match="device"):
        SubprocessEngine(Path(sys.executable), tmp_path / "model.yaml", device=policy)


@pytest.mark.parametrize("policy,actual", [("cpu", "cpu"), ("cuda", "cuda"), ("auto", "cuda")])
def test_policy_passes_explicit_device_and_reports_manifest(
    setup: Any, payload: Any, policy: str, actual: str
) -> None:
    metadata, path = finish(setup, payload, device_stub(setup[1], policy))
    assert metadata["state"] == "succeeded"
    assert metadata["device"] == ("cuda:Stub GPU" if actual == "cuda" else "cpu")
    assert json.loads((path.parent / "devices.json").read_text()) == [actual]


@pytest.mark.parametrize("failure", ["no_device", "no_build"])
def test_auto_unavailable_cuda_retries_cpu_and_logs_warning(
    setup: Any, payload: Any, caplog: Any, failure: str
) -> None:
    metadata, path = finish(setup, payload, device_stub(setup[1], "auto", failure))
    assert metadata["state"] == "succeeded"
    assert metadata["device"] == "cpu"
    assert json.loads((path.parent / "devices.json").read_text()) == ["cuda", "cpu"]
    assert any(
        record.levelno == logging.WARNING and "engine_cpu_fallback" in record.message
        for record in caplog.records
    )
    log = (path.parent / f"{path.name}.engine.log").read_text()
    assert "cuda:" in log and "succeeded" in log


def test_strict_cuda_never_falls_back(setup: Any, payload: Any, caplog: Any) -> None:
    metadata, path = finish(setup, payload, device_stub(setup[1], "cuda", "no_device"))
    assert metadata["state"] == "failed"
    assert metadata["error"]["code"] == "engine_error"
    assert "device" not in metadata
    assert json.loads((path.parent / "devices.json").read_text()) == ["cuda"]
    assert "engine_cpu_fallback" not in caplog.text


@pytest.mark.parametrize("failure", ["memory", "unrelated", "malformed"])
def test_auto_does_not_mask_other_engine_errors(
    setup: Any, payload: Any, caplog: Any, failure: str
) -> None:
    metadata, path = finish(setup, payload, device_stub(setup[1], "auto", failure))
    assert metadata["state"] == "failed"
    assert metadata["error"]["code"] == "engine_error"
    assert json.loads((path.parent / "devices.json").read_text()) == ["cuda"]
    assert "engine_cpu_fallback" not in caplog.text


@pytest.mark.parametrize("policy", ["auto", "cuda"])
def test_a_long_run_never_falls_back_to_the_cpu(
    setup: Any, payload: Any, caplog: Any, policy: str
) -> None:
    # ADR-0029 item 13: a GPU worker takes a run over 1,000 steps, and it stays on the GPU.
    setup[1].settings.engine_device = policy
    metadata, path = finish(
        setup, payload | {"max_steps": 1001}, device_stub(setup[1], policy, "no_device")
    )
    assert metadata["state"] == "failed"
    assert metadata["error"]["code"] == "engine_error"
    assert json.loads((path.parent / "devices.json").read_text()) == ["cuda"]
    assert "engine_cpu_fallback" not in caplog.text


def test_auto_still_falls_back_for_a_run_of_1000_steps(setup: Any, payload: Any) -> None:
    setup[1].settings.engine_device = "auto"
    metadata, path = finish(
        setup, payload | {"max_steps": 1000}, device_stub(setup[1], "auto", "no_device")
    )
    assert metadata["state"] == "succeeded"
    assert json.loads((path.parent / "devices.json").read_text()) == ["cuda", "cpu"]


def test_auto_validation_failure_does_not_retry(setup: Any, payload: Any) -> None:
    metadata, path = finish(
        setup, payload, device_stub(setup[1], "auto", "no_device", failure_exit=2)
    )
    assert metadata["state"] == "failed"
    assert json.loads((path.parent / "devices.json").read_text()) == ["cuda"]


def test_auto_retry_shares_timeout_budget(setup: Any, payload: Any, caplog: Any) -> None:
    started = time.monotonic()
    metadata, path = finish(
        setup,
        payload,
        device_stub(setup[1], "auto", "no_device", timeout=1.5, delay=1),
    )
    assert metadata["state"] == "failed"
    assert metadata["error"]["code"] == "engine_error"
    assert time.monotonic() - started < 2.5
    assert "engine_timeout" in caplog.text
    assert json.loads((path.parent / "devices.json").read_text()) == ["cuda", "cpu"]


@pytest.mark.parametrize("policy", ["cpu", "cuda", "auto"])
def test_health_reports_configured_policy(setup: Any, policy: str) -> None:
    client, service, _ = setup
    service.settings.engine_device = policy
    assert client.get("/v1/health").json()["engine_device"] == policy


def test_api_factory_uses_configured_device(setup: Any) -> None:
    from wildfirebg_api.main import create_app

    _, service, _ = setup
    service.settings.engine_device = "auto"
    app = create_app(service.settings, queue=service.queue)
    assert app.state.service.engine.device == "auto"


@pytest.mark.parametrize("manifest", [None, {}, {"device": 7}, {"device": ""}, "invalid JSON"])
def test_legacy_manifest_does_not_break_run_metadata(
    setup: Any, payload: Any, manifest: Any
) -> None:
    client, service, engine = setup
    submitted = client.post("/v1/runs", json=payload).json()
    assert "device" not in client.get(submitted["links"]["self"]).json()
    assert Worker(service.queue, engine, service.landscapes, service.settings).once()
    with service.queue.connect() as conn:
        if manifest is None:
            conn.execute(
                "DELETE FROM run_outputs WHERE run_id = %s AND name = 'run_manifest.json'",
                (submitted["id"],),
            )
        else:
            content = manifest if isinstance(manifest, str) else json.dumps(manifest)
            conn.execute(
                "UPDATE run_outputs SET content = %s WHERE run_id = %s"
                " AND name = 'run_manifest.json'",
                (content.encode(), submitted["id"]),
            )
    response = client.get(submitted["links"]["self"])
    assert response.status_code == 200
    assert "device" not in response.json()


def test_metadata_reads_only_the_stored_manifest(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    service.settings.keep_run_files = True
    submitted = client.post("/v1/runs", json=payload).json()
    assert Worker(service.queue, engine, service.landscapes, service.settings).once()
    row = service.queue.get(submitted["id"])
    with service.queue.connect() as conn:
        conn.execute(
            "UPDATE run_outputs SET content = %s WHERE run_id = %s AND name = 'run_manifest.json'",
            (json.dumps({"device": "cpu"}).encode(), submitted["id"]),
        )
    # A manifest left on a worker disk, by this attempt or a stale one, is never read.
    attempt = service.settings.runs_dir / row["id"] / row["lease_token"]
    (attempt / "run_manifest.json").write_text(json.dumps({"device": "cuda:disk"}))
    stale = attempt.parent / "stale-lease"
    stale.mkdir()
    (stale / "run_manifest.json").write_text(json.dumps({"device": "cuda:stale"}))
    assert client.get(submitted["links"]["self"]).json()["device"] == "cpu"


def test_device_response_fields_are_optional_in_contract(setup: Any) -> None:
    contract = (Path(__file__).parents[2] / "docs/api.md").read_text()
    schemas = setup[0].get("/openapi.json").json()["components"]["schemas"]
    for model, field in [("Health", "engine_device"), ("RunMetadata", "device")]:
        assert field in schemas[model]["properties"]
        assert field not in schemas[model].get("required", [])
        assert f"`{field}`" in contract
