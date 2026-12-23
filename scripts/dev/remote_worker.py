# SPDX-License-Identifier: GPL-3.0-or-later
"""Process and preflight checks for the Windows remote-worker launcher."""

import argparse
import json
import os
import subprocess
import sys
import time
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from psycopg import Error
from psycopg.conninfo import conninfo_to_dict
from wildfirebg_api.queue import Queue

from deploy.landscapes import verify

from .local_stack import (
    DemoError,
    check_engine,
    owned_process,
    process_record,
    read_env,
    stop_process,
)

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "runs/remote-worker"
CONFIG = ROOT / ".env.worker"
PID = RUNTIME / "worker.pid.json"
LOG = RUNTIME / "worker.log"
TASK_NAME = "WildfireBG remote worker"
# Pause before the supervisor restarts a worker process that raised.
RESTART_DELAY_S = 10.0


def read_config(path: Path) -> dict[str, str]:
    settings = read_env(path)
    uri = settings.get("WILDFIRE_DATABASE_URL", "")
    invalid = "Set WILDFIRE_DATABASE_URL in .env.worker to the wildfire_worker PostgreSQL URI."
    if not uri.startswith(("postgresql://", "postgres://")):
        raise DemoError(invalid)
    try:
        connection = conninfo_to_dict(uri)
    except (Error, ValueError):
        raise DemoError(invalid) from None
    if connection.get("user") != "wildfire_worker" or not all(
        connection.get(key) for key in ("host", "dbname", "password")
    ):
        raise DemoError(invalid)
    return settings


def engine_binary(override: str | None) -> Path:
    if override:
        candidates = [ROOT / override]
    else:
        candidates = []
        for build in (ROOT / "sim/build-cuda", ROOT / "sim/build"):
            cache = build / "CMakeCache.txt"
            if (
                cache.is_file()
                and "WILDFIRE_ENABLE_CUDA:BOOL=ON"
                in cache.read_text(encoding="utf-8", errors="replace").splitlines()
            ):
                candidates.extend(
                    (build / "Release/wildfire-sim.exe", build / "wildfire-sim.exe")
                )
    for candidate in candidates:
        if candidate.is_file():
            binary = candidate.resolve()
            check_engine(binary)
            return binary
    raise DemoError(
        "CUDA engine binary missing. Build sim/build-cuda with Ninja as documented in "
        "docs/runbook.md (Choose the engine device), or set WILDFIRE_ENGINE_BIN in .env.worker."
    )


def verify_landscapes(root: Path) -> None:
    pins = {
        "synthetic-01": ROOT / "data/synthetic/synthetic-01/manifest.json",
        "kresna": ROOT / "data/landscapes/kresna/manifest.json",
    }
    manifests = {path.parent.name: path for path in root.glob("*/manifest.json")}
    for name in sorted(pins.keys() | manifests.keys()):
        deployed = root / name / "manifest.json"
        pin = pins.get(name, deployed)
        try:
            local_checksums = json.loads(deployed.read_text(encoding="utf-8"))[
                "checksums"
            ]
            if (
                name in pins
                and local_checksums
                != json.loads(pin.read_text(encoding="utf-8"))["checksums"]
            ):
                raise ValueError("Manifest checksums differ from the checkout")
            verify(deployed.parent, pin)
        except (OSError, TypeError, ValueError, KeyError):
            raise DemoError(
                f"Landscape checksum verification failed for {name}. "
                "Install its verified rasters and manifest from the deployed release."
            ) from None


def check_database(uri: str) -> bool:
    try:
        return Queue(uri).healthy()
    except (Error, ValueError):
        return False


def read_pid() -> dict:
    return json.loads(PID.read_text(encoding="utf-8")) if PID.exists() else {}


@contextmanager
def command_lock() -> Iterator[None]:
    import msvcrt

    RUNTIME.mkdir(parents=True, exist_ok=True)
    with (RUNTIME / "command.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            # Windows permits locking past EOF on an empty file.
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise DemoError(
                "Another remote-worker command is in progress. Retry shortly."
            ) from None
        yield


def start(what_if: bool) -> None:
    if process := owned_process(read_pid()):
        print(f"Remote worker already running (PID {process.pid}).")
        return

    config = read_config(CONFIG)
    engine = engine_binary(config.get("WILDFIRE_ENGINE_BIN"))
    landscapes = (
        ROOT / config.get("WILDFIRE_LANDSCAPES_DIR", "data/landscapes")
    ).resolve()
    verify_landscapes(landscapes)
    if what_if:
        print(
            "Dry run passed. Engine executable and landscape checksums checked locally."
        )
        return

    uri = config["WILDFIRE_DATABASE_URL"]
    if not check_database(uri):
        # Not fatal: at logon the tailnet may not be up yet, and the worker retries by itself.
        print(
            "PostgreSQL queue unreachable. Starting anyway; the worker keeps retrying. "
            "Check the tailnet, database publish and worker login."
        )
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("WILDFIRE_")
    }
    env.update(
        WILDFIRE_DATABASE_URL=uri,
        WILDFIRE_ENGINE_DEVICE="auto",
        WILDFIRE_ENGINE_BIN=str(engine),
        WILDFIRE_ENGINE_CONFIG=str(ROOT / "config/spread_model.yaml"),
        WILDFIRE_LANDSCAPES_DIR=str(landscapes),
        WILDFIRE_RUNS_DIR=str(RUNTIME / "outputs"),
        WILDFIRE_WORKER_NAME="laptop-rtx5050",
        WILDFIRE_WORKER_PUBLIC_NAME="Laptop RTX 5050",
        WILDFIRE_WORKER_CLAIM_DELAY_S="0",
        WILDFIRE_ENGINE_TIMEOUT_S="135",
    )
    temporary = PID.with_suffix(".tmp")
    with LOG.open("ab") as log:
        child = subprocess.Popen(
            [sys.executable, "-u", "-m", "scripts.dev.remote_worker", "serve"],
            cwd=ROOT,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    try:
        temporary.write_text(json.dumps(process_record(child.pid)), encoding="utf-8")
        temporary.replace(PID)
    except BaseException:
        child.terminate()
        child.wait()
        raise
    print(
        f"Remote worker started (PID {child.pid}). Log: runs/remote-worker/worker.log"
    )


def status() -> None:
    process = owned_process(read_pid())
    print(
        f"Remote worker running (PID {process.pid})."
        if process
        else "Remote worker stopped."
    )
    try:
        uri = read_config(CONFIG)["WILDFIRE_DATABASE_URL"]
    except (DemoError, OSError, UnicodeError):
        print("PostgreSQL queue reachability unknown. Configure .env.worker first.")
    else:
        print(
            "PostgreSQL queue reachable."
            if check_database(uri)
            else "PostgreSQL queue unreachable."
        )
    if LOG.is_file():
        print("Last 15 lines of runs/remote-worker/worker.log")
        with LOG.open(encoding="utf-8", errors="replace") as log:
            for line in deque(log, maxlen=15):
                print(line.rstrip())


def serve() -> int:
    try:
        from wildfirebg_api.worker import main as worker_main

        worker_main()
    except Exception as exc:  # noqa: BLE001
        # Keep tracebacks and libpq connection details out of the worker log.
        print(
            f"Remote worker exited ({type(exc).__name__}). Run status before restarting.",
            file=sys.stderr,
        )
        return 1
    return 0


def serve_forever(
    sleep: Callable[[float], None] = time.sleep,
    should_stop: Callable[[], bool] = lambda: False,
) -> int:
    """Supervisor: run the worker again after any unexpected exit, with a pause.

    The worker already retries database outages by itself. This catches the rest (an engine
    start-up error, a crash of the Python code), so no human restarts the process.
    """
    while not should_stop():
        serve()
        sleep(RESTART_DELAY_S)
    return 0


def task_command(script: str, environment: dict[str, str]) -> int:
    """Run a Task Scheduler script as the current user, without elevation."""
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, **environment},
    )
    # Messages carry only the task name, never the worker configuration.
    print((result.stdout or result.stderr).strip())
    return result.returncode


INSTALL_TASK = """
$ErrorActionPreference = 'Stop'
$me = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $env:WF_ARGS
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $me
$principal = New-ScheduledTaskPrincipal -UserId $me -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName $env:WF_TASK -Action $action -Trigger $trigger `
    -Principal $principal -Settings $settings -Force | Out-Null
Write-Output "Task '$env:WF_TASK' installed for $me."
"""
REMOVE_TASK = """
$ErrorActionPreference = 'Stop'
if (-not (Get-ScheduledTask -TaskName $env:WF_TASK -ErrorAction SilentlyContinue)) {
    Write-Output "Task '$env:WF_TASK' not installed."
    exit 0
}
Unregister-ScheduledTask -TaskName $env:WF_TASK -Confirm:$false
Write-Output "Task '$env:WF_TASK' removed."
"""


def install_task() -> int:
    """Start the worker at every logon of this Windows user (restarts after a power cut)."""
    script = ROOT / "scripts/dev/remote_worker.ps1"
    arguments = (
        "-NoProfile -ExecutionPolicy RemoteSigned -WindowStyle Hidden "
        f'-File "{script}" start'
    )
    return task_command(INSTALL_TASK, {"WF_TASK": TASK_NAME, "WF_ARGS": arguments})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=("start", "stop", "status", "serve", "install-task", "remove-task"),
    )
    parser.add_argument(
        "--what-if", action="store_true", help="Check local startup prerequisites"
    )
    args = parser.parse_args()
    if args.what_if and args.command != "start":
        parser.error("--what-if requires start")
    if args.command == "serve":
        return serve_forever()
    if args.command == "install-task":
        return install_task()
    if args.command == "remove-task":
        return task_command(REMOVE_TASK, {"WF_TASK": TASK_NAME})
    try:
        if not RUNTIME.resolve().is_relative_to(ROOT):
            raise DemoError(
                "Remote-worker runtime directory must stay inside the checkout."
            )
        if args.command == "status":
            status()
        elif args.what_if:
            start(what_if=True)
        elif args.command == "start":
            with command_lock():
                start(what_if=False)
        else:
            with command_lock():
                stop_process(read_pid())
                PID.unlink(missing_ok=True)
                print("Remote worker stopped.")
    except DemoError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001
        # Launcher errors can also contain .env.worker values.
        print(f"Remote-worker command failed ({type(exc).__name__}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
