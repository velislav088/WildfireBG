# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

import local_stack as stack
import psutil
import pytest


def test_dotenv_is_data_not_shell(tmp_path: Path) -> None:
    path = tmp_path / ".env"
    path.write_text(
        '# comment\nPG_BIN="C:/some path/bin"\nVALUE=$(whoami)\n', encoding="utf-8"
    )
    assert stack.read_env(path) == {"PG_BIN": "C:/some path/bin", "VALUE": "$(whoami)"}


def test_missing_engine_has_clear_error(tmp_path: Path) -> None:
    with pytest.raises(stack.DemoError, match="engine binary"):
        stack.check_engine(tmp_path / "missing-engine")


def test_database_ownership_normalizes_windows_path_separators(tmp_path: Path) -> None:
    data = tmp_path / "postgres"
    assert stack.database_matches(
        ["postgres", "-D", str(data).replace("\\", "/")], data
    )
    assert not stack.database_matches(["postgres", "-D", str(tmp_path / "other")], data)


def test_port_in_use_has_clear_error() -> None:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        with pytest.raises(stack.DemoError, match="port .* in use"):
            stack.check_port(listener.getsockname()[1])


def test_database_unreachable_is_clear_and_does_not_print_credentials() -> None:
    with socket.socket() as reserved:
        reserved.bind(("127.0.0.1", 0))
        port = reserved.getsockname()[1]
        with pytest.raises(
            stack.DemoError, match="Database is not reachable"
        ) as failure:
            stack.check_database(
                f"postgresql://private:secret@127.0.0.1:{port}/postgres"
            )
        assert "secret" not in str(failure.value)


def test_unowned_directory_is_never_deleted(tmp_path: Path) -> None:
    runtime = tmp_path / "runs/local-demo"
    runtime.mkdir(parents=True)
    secret = runtime / "keep.txt"
    secret.write_text("user data")
    with pytest.raises(stack.DemoError, match="owner marker"):
        stack.Runtime(tmp_path).remove()
    assert secret.read_text() == "user data"


def test_runtime_cleanup_and_keep_data(tmp_path: Path) -> None:
    runtime = stack.Runtime(tmp_path)
    runtime.initialize()
    (runtime.path / "output.txt").write_text("generated")
    runtime.stop(keep_data=True)
    assert (runtime.path / "output.txt").exists()
    runtime.stop(keep_data=False)
    assert not runtime.path.exists()


def test_symlink_runtime_cannot_escape_workspace(tmp_path: Path) -> None:
    outside = tmp_path.parent / (tmp_path.name + "-external")
    outside.mkdir()
    try:
        (tmp_path / "runs").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Symlink creation unavailable to this Windows user")
    with pytest.raises(stack.DemoError, match="outside"):
        stack.Runtime(tmp_path)


def test_pid_reuse_does_not_kill_unrelated_process() -> None:
    current = psutil.Process()
    record = {"pid": current.pid, "created": current.create_time() - 100}
    assert stack.owned_process(record) is None
    stack.stop_process(record)
    assert current.is_running()


def test_stops_actual_owned_child() -> None:
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        record = stack.process_record(child.pid)
        stack.stop_process(record)
        child.wait(timeout=5)
        assert child.poll() is not None
    finally:
        if child.poll() is None:
            child.kill()
            child.wait()


def test_wrong_repository_marker_is_not_adopted(tmp_path: Path) -> None:
    runtime = stack.Runtime(tmp_path)
    runtime.initialize()
    (runtime.path / "owner.json").write_text('{"repository":"elsewhere"}')
    with pytest.raises(stack.DemoError, match="owner marker"):
        runtime.remove()


def test_failed_startup_removes_owned_processes_and_data(tmp_path: Path) -> None:
    runtime = stack.Runtime(tmp_path)
    runtime.initialize()
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    runtime.state["processes"] = {"api": stack.process_record(child.pid)}
    runtime.save()
    runtime.stop()
    child.wait(timeout=5)
    assert not runtime.path.exists()
    assert not psutil.pid_exists(child.pid)


@pytest.mark.parametrize("ownership", ["marker", "engine_output"])
def test_exited_parent_cannot_leave_an_orphan_child(
    tmp_path: Path, ownership: str
) -> None:
    runtime = stack.Runtime(tmp_path)
    runtime.initialize()
    runtime.state.update(
        {
            "instance": uuid4().hex,
            "started": time.time() - 1,
            "engine_exe": str(Path(sys._base_executable).resolve()),
        }
    )
    env = dict(os.environ)
    if ownership == "marker":
        env["WILDFIRE_DEMO_INSTANCE"] = runtime.state["instance"]
    command = [sys.executable, "-c", "import time; time.sleep(60)"]
    if ownership == "engine_output":
        command += ["--out", str(runtime.path / "outputs/run_test/output")]
    parent_code = (
        "import subprocess; p=subprocess.Popen("
        + repr(command)
        + ",stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); print(p.pid,flush=True)"
    )
    parent = subprocess.Popen(
        [sys.executable, "-c", parent_code], env=env, stdout=subprocess.PIPE, text=True
    )
    runtime.state["processes"]["worker"] = stack.process_record(parent.pid)
    child_pid = int(parent.stdout.readline())
    parent.wait(timeout=5)
    runtime.save()
    try:
        runtime.stop()
        assert (
            not psutil.pid_exists(child_pid)
            or psutil.Process(child_pid).status() == psutil.STATUS_ZOMBIE
        )
        assert not runtime.path.exists()
    finally:
        if (
            psutil.pid_exists(child_pid)
            and psutil.Process(child_pid).status() != psutil.STATUS_ZOMBIE
        ):
            psutil.Process(child_pid).kill()


def test_failed_startup_keeps_diagnostics_in_error_after_cleanup(
    tmp_path: Path,
) -> None:
    runtime = stack.Runtime(tmp_path)
    runtime.initialize()
    with (
        pytest.raises(stack.DemoError) as failure,
        stack.startup_guard(runtime, {"API_TOKEN": "private-value"}),
    ):
        (runtime.path / "logs/migrate.log").write_text("migration failed private-value")
        raise stack.DemoError("migrate failed")
    assert "migration failed" in str(failure.value)
    assert "private-value" not in str(failure.value)
    assert not runtime.path.exists()


def test_env_file_rejects_invalid_names(tmp_path: Path) -> None:
    path = tmp_path / ".env"
    path.write_text("not a variable=value\n")
    with pytest.raises(stack.DemoError, match=".env"):
        stack.read_env(path)


@pytest.mark.skipif(os.name == "nt", reason="Native Linux shell entry point")
def test_shell_launcher_quotes_paths_and_preserves_arguments(tmp_path: Path) -> None:
    root = tmp_path / "demo checkout with spaces"
    scripts = root / "scripts/dev"
    scripts.mkdir(parents=True)
    shutil.copyfile(Path(__file__).with_name("demo.sh"), scripts / "demo.sh")
    python = root / "api/.venv/bin/python"
    python.parent.mkdir(parents=True)
    python.write_text('#!/usr/bin/env bash\nprintf "%s\\n" "$@"\n')
    python.chmod(0o755)
    result = subprocess.run(
        ["bash", str(scripts / "demo.sh"), "stop", "--keep-data"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert result.stdout.splitlines() == [
        str(scripts / "local_stack.py"),
        "stop",
        "--keep-data",
    ]


def test_repository_landscapes_are_an_extra_root_by_default(tmp_path: Path) -> None:
    assert stack.extra_landscape_roots({}, tmp_path) == str(
        (tmp_path / "data/landscapes").resolve()
    )
    assert stack.extra_landscape_roots(
        {"WILDFIRE_EXTRA_LANDSCAPES_DIRS": "C:/tiles"}, tmp_path
    ) == "C:/tiles"


def test_api_launch_preserves_socket_peer_for_application_proxy_trust(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    vite = tmp_path / "web/node_modules/vite/bin/vite.js"
    vite.parent.mkdir(parents=True)
    vite.touch()
    landscape = tmp_path / "tiles/synthetic-01"
    landscape.mkdir(parents=True)
    (landscape / "manifest.json").write_text(json.dumps({"rows": 512, "cols": 512}))
    monkeypatch.setattr(stack, "check_engine", lambda _: "0.2.0")
    monkeypatch.setattr(stack, "check_port", lambda _: None)
    monkeypatch.setattr(stack, "check_database", lambda _: None)
    monkeypatch.setattr(stack.shutil, "which", lambda _: sys.executable)
    monkeypatch.setattr(stack.subprocess, "check_output", lambda *a, **kw: b"pg_ctl 16.6")
    monkeypatch.setattr(stack.subprocess, "run", lambda *a, **kw: None)
    commands = []

    def capture_launch(command: list[str], **kwargs: object) -> None:
        commands.append(command)
        raise stack.DemoError("captured API launch")

    monkeypatch.setattr(stack.subprocess, "Popen", capture_launch)
    monkeypatch.setenv("PG_BIN", str(tmp_path / "pg"))
    monkeypatch.setenv("WILDFIRE_LANDSCAPES_DIR", str(landscape.parent))
    with pytest.raises(stack.DemoError, match="captured API launch"):
        stack.start(tmp_path)
    assert commands[0][1:4] == ["-m", "uvicorn", "wildfirebg_api.main:app"]
    assert "--no-proxy-headers" in commands[0]
