# SPDX-License-Identifier: GPL-3.0-or-later
"""Start/stop an owned, loopback-only development stack. No Docker is required."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import urlopen
from uuid import uuid4

try:
    import psutil
except ImportError:
    raise SystemExit(
        'Missing psutil. Activate api/.venv and run: pip install -e "api[dev]"'
    )


class DemoError(Exception):
    pass


def read_env(path: Path) -> dict[str, str]:
    values = {}
    if not path.exists():
        return values
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if not separator or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            raise DemoError(f"Invalid .env assignment on line {number}")
        if value[:1] in ("'", '"'):
            if len(value) < 2 or value[-1] != value[0]:
                raise DemoError(f"Unclosed .env quote on line {number}")
            value = value[1:-1]
        values[key] = value
    return values


def process_record(pid: int) -> dict[str, Any]:
    return {"pid": pid, "created": psutil.Process(pid).create_time()}


def database_matches(command: list[str], data: Path) -> bool:
    try:
        return (
            Path(command[0]).stem.lower() == "postgres"
            and Path(command[command.index("-D") + 1]).resolve() == data.resolve()
        )
    except (ValueError, IndexError, OSError):
        return False


def owned_process(record: dict[str, Any]) -> psutil.Process | None:
    try:
        process = psutil.Process(record["pid"])
        if (
            abs(process.create_time() - record["created"]) < 0.001
            and process.status() != psutil.STATUS_ZOMBIE
        ):
            return process
    except (psutil.Error, KeyError, ValueError, TypeError):
        pass
    return None


def stop_process(record: dict[str, Any]) -> None:
    process = owned_process(record)
    if process is None:
        return
    try:
        children = process.children(recursive=True)
        process.terminate()
        for child in children:
            try:
                child.terminate()
            except psutil.NoSuchProcess:
                pass
        _, alive = psutil.wait_procs([process, *children], timeout=5)
        for survivor in alive:
            try:
                survivor.kill()
            except psutil.NoSuchProcess:
                pass
        _, alive = psutil.wait_procs(alive, timeout=5)
        alive = [item for item in alive if item.status() != psutil.STATUS_ZOMBIE]
        if alive:
            raise DemoError("A demo process did not stop; runtime data was retained")
    except psutil.NoSuchProcess:
        pass


class Runtime:
    def __init__(self, repository: Path) -> None:
        self.repository = repository.resolve()
        self.path = self.repository / "runs/local-demo"
        self.validate_path()
        self.state: dict[str, Any] = {"processes": {}}
        state_file = self.path / "state.json"
        if state_file.exists():
            try:
                self.state = json.loads(state_file.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise DemoError(
                    "Invalid demo state; inspect runs/local-demo/state.json"
                ) from exc

    def validate_path(self) -> None:
        resolved = self.path.resolve()
        if not resolved.is_relative_to(self.repository) or self.path.is_symlink():
            raise DemoError(
                "Demo runtime resolves outside the repository or uses a symlink"
            )

    def validate_owner(self) -> None:
        self.validate_path()
        try:
            marker = json.loads((self.path / "owner.json").read_text(encoding="utf-8"))
            if marker != {"repository": str(self.repository), "schema_version": 1}:
                raise ValueError("Unexpected owner")
        except (OSError, ValueError) as exc:
            raise DemoError(
                "Refusing to adopt/delete data without a matching owner marker"
            ) from exc

    def initialize(self) -> None:
        if self.path.exists():
            self.validate_owner()
        else:
            self.path.mkdir(parents=True)
            (self.path / "owner.json").write_text(
                json.dumps({"repository": str(self.repository), "schema_version": 1}),
                encoding="utf-8",
            )
        (self.path / "logs").mkdir(exist_ok=True)
        self.save()

    def save(self) -> None:
        self.validate_owner()
        temporary = self.path / "state.json.tmp"
        temporary.write_text(json.dumps(self.state, indent=2), encoding="utf-8")
        temporary.replace(self.path / "state.json")

    def remove(self) -> None:
        if self.path.exists():
            # Recheck absolute containment and ownership immediately before deletion.
            self.validate_owner()
            shutil.rmtree(self.path.resolve())

    def stop(self, keep_data: bool = False) -> None:
        if not self.path.exists():
            return
        self.validate_owner()
        recovered = self.recover_processes()
        processes = self.state.get("processes", {})
        for name in ("web", "worker", "api", "database"):
            if name in processes:
                stop_process(processes[name])
        for record in recovered:
            stop_process(record)
        if self.recover_processes():
            raise DemoError(
                "A demo process survived cleanup; runtime data was retained"
            )
        self.state["processes"] = {}
        if keep_data:
            self.save()
        else:
            self.remove()

    def recover_processes(self) -> list[dict[str, Any]]:
        """Recover orphans by unique inherited marker or an owned engine --out path.

        The adapter intentionally scrubs its environment, so engine children are
        identified by the configured executable and generated output location.
        No process environment values are logged or stored during this lookup.
        """
        instance = self.state.get("instance")
        if not instance:
            return []
        result = []
        for process in psutil.process_iter(["pid", "create_time", "exe"]):
            try:
                if (
                    process.pid == os.getpid()
                    or process.create_time() < self.state["started"]
                    or process.status() == psutil.STATUS_ZOMBIE
                ):
                    continue
                marked = process.environ().get("WILDFIRE_DEMO_INSTANCE") == instance
                engine = self.state.get("engine_exe")
                if (
                    not marked
                    and engine
                    and Path(process.exe()).resolve() == Path(engine).resolve()
                ):
                    command = process.cmdline()
                    if "--out" in command:
                        output = Path(command[command.index("--out") + 1]).resolve()
                        marked = output.is_relative_to(
                            (self.path / "outputs").resolve()
                        )
                if marked:
                    result.append(process_record(process.pid))
            except (psutil.Error, OSError, ValueError, IndexError):
                continue
        return result


@contextmanager
def startup_guard(runtime: Runtime, env: dict[str, str]) -> Iterator[None]:
    try:
        yield
    except (Exception, KeyboardInterrupt) as original:
        message = str(original) or "Startup cancelled"
        for path in sorted((runtime.path / "logs").glob("*.log")):
            try:
                tail = path.read_text(encoding="utf-8", errors="replace")[-700:].strip()
                if tail:
                    message += f"\n{path.name} (last lines):\n{tail}"
            except OSError:
                continue
        for key, value in env.items():
            if re.search("SECRET|PASSWORD|TOKEN|DATABASE_URL", key) and len(value) >= 4:
                message = message.replace(value, "[redacted]")
        message = re.sub(r"://[^/@\s]+:[^/@\s]+@", "://[redacted]@", message)
        try:
            runtime.stop()
        except (DemoError, OSError, psutil.Error) as cleanup:
            message += f"\nCleanup incomplete: {cleanup}"
        raise DemoError(message) from original


def hidden() -> dict[str, Any]:
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}


def check_engine(binary: Path) -> str:
    if not binary.is_file():
        raise DemoError(
            f"Missing engine binary: {binary}. Build the CPU engine (docs/runbook.md)."
        )
    try:
        result = subprocess.run(
            [str(binary), "--version"],
            capture_output=True,
            timeout=5,
            check=True,
            **hidden(),
        )
        return str(json.loads(result.stdout)["engine_version"])
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        raise DemoError("The engine binary cannot run or report its version") from exc


def check_port(port: int) -> None:
    if not 1 <= port <= 65535:
        raise DemoError("Demo ports must be between 1 and 65535")
    with socket.socket() as listener:
        try:
            listener.bind(("127.0.0.1", port))
        except OSError as exc:
            raise DemoError(
                f"Demo port {port} is in use; stop its owner or change .env ports"
            ) from exc


def check_database(url: str) -> None:
    import psycopg

    try:
        with psycopg.connect(url, connect_timeout=3) as connection:
            connection.execute("SELECT 1")
    except psycopg.Error as exc:
        raise DemoError(
            "Database is not reachable; inspect runs/local-demo/logs/postgres.log"
        ) from exc


def wait_url(url: str, timeout: float = 30) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return
        except (OSError, URLError):
            pass
        time.sleep(0.2)
    raise DemoError(f"Service is not reachable: {url}; inspect runs/local-demo/logs")



def extra_landscape_roots(env: dict[str, str], repository: Path) -> str:
    """Landscape roots served next to synthetic-01.

    By default this is the repository's data/landscapes, where
    scripts/data/make_bulgaria_landscape.py writes the Kresna tile. The API skips
    tiles whose rasters are not built, so a checkout without them still starts.
    """
    configured = env.get("WILDFIRE_EXTRA_LANDSCAPES_DIRS")
    if configured is not None:
        return configured
    return str((repository / "data/landscapes").resolve())

def start(repository: Path) -> None:
    repository = repository.resolve()
    env = dict(os.environ) | read_env(repository / ".env")
    runtime = Runtime(repository)
    if runtime.path.exists():
        runtime.validate_owner()
        if (
            any(
                owned_process(record)
                for record in runtime.state.get("processes", {}).values()
            )
            or runtime.recover_processes()
        ):
            raise DemoError(
                "Demo already running; use status or stop before starting again"
            )
    python = Path(sys.executable)
    candidates = [
        repository / "sim/build/Release/wildfire-sim.exe",
        repository / "sim/build/wildfire-sim.exe",
        repository / "sim/build/wildfire-sim",
    ]
    engine = (
        Path(env["WILDFIRE_ENGINE_BIN"])
        if env.get("WILDFIRE_ENGINE_BIN")
        else next(
            (path for path in candidates if path.is_file()),
            candidates[0 if os.name == "nt" else 2],
        )
    )
    if not engine.is_absolute():
        engine = repository / engine
    engine = engine.resolve()
    version = check_engine(engine)
    node = shutil.which("node")
    vite = repository / "web/node_modules/vite/bin/vite.js"
    if not node or not vite.is_file():
        raise DemoError("Missing Node/Vite. Install Node 20+ and run: cd web; npm ci")
    if not env.get("PG_BIN") and not shutil.which("pg_ctl"):
        raise DemoError(
            "Missing PostgreSQL 16 binaries; set PG_BIN in .env (docs/runbook.md)"
        )
    pg_bin = (
        Path(env["PG_BIN"])
        if env.get("PG_BIN")
        else Path(shutil.which("pg_ctl")).parent
    )
    if not pg_bin.is_absolute():
        pg_bin = repository / pg_bin
    pg_bin = pg_bin.resolve()
    try:
        pg_version = subprocess.check_output(
            [str(pg_bin / "pg_ctl"), "--version"], **hidden()
        )
        if not re.search(rb"\b16\.", pg_version):
            raise DemoError("The demo requires PostgreSQL 16 binaries")
    except OSError as exc:
        raise DemoError("Missing PostgreSQL 16 binaries in PG_BIN") from exc
    try:
        api_port = int(env.get("WILDFIRE_API_PORT", "8000"))
        web_port = int(env.get("WILDFIRE_WEB_PORT", "5173"))
        db_port = int(env.get("WILDFIRE_DEMO_DB_PORT", "5433"))
    except ValueError as exc:
        raise DemoError("Demo ports in .env must be integers") from exc
    if len({api_port, web_port, db_port}) != 3:
        raise DemoError("API, web and database ports must be different")
    for port in (api_port, web_port, db_port):
        check_port(port)
    runtime.initialize()
    runtime.state.update(
        {"instance": uuid4().hex, "started": time.time(), "engine_exe": str(engine)}
    )
    env["WILDFIRE_DEMO_INSTANCE"] = runtime.state["instance"]
    logs = runtime.path / "logs"
    api_url, web_url = f"http://127.0.0.1:{api_port}", f"http://127.0.0.1:{web_port}"
    runtime.state.update({"api_url": api_url, "web_url": web_url})
    runtime.save()

    def run(command: list[str], label: str, timeout: int = 60) -> None:
        try:
            with (logs / f"{label}.log").open("ab") as log:
                subprocess.run(
                    command,
                    cwd=repository,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=log,
                    stderr=log,
                    check=True,
                    timeout=timeout,
                    **hidden(),
                )
        except (OSError, subprocess.SubprocessError) as exc:
            raise DemoError(
                f"{label} failed; inspect {logs / (label + '.log')}"
            ) from exc

    def spawn(command: list[str], label: str) -> None:
        with (logs / f"{label}.log").open("ab") as log:
            process = subprocess.Popen(
                command,
                cwd=repository,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
                **hidden(),
                start_new_session=os.name != "nt",
            )
        try:
            runtime.state["processes"][label] = process_record(process.pid)
        except psutil.NoSuchProcess as exc:
            raise DemoError(f"{label} exited during startup; inspect its log") from exc
        runtime.save()

    with startup_guard(runtime, env):
        landscape_root = Path(
            env.get("WILDFIRE_LANDSCAPES_DIR", str(runtime.path / "landscapes"))
        )
        if not landscape_root.is_absolute():
            landscape_root = repository / landscape_root
        landscape_root = landscape_root.resolve()
        if "WILDFIRE_LANDSCAPES_DIR" not in env:
            run(
                [
                    str(python),
                    "scripts/data/make_synthetic_landscape.py",
                    "--seed",
                    "7",
                    "--size",
                    "512",
                    "--out",
                    str(landscape_root / "synthetic-01"),
                ],
                "landscape",
            )
        try:
            manifest = json.loads(
                (landscape_root / "synthetic-01/manifest.json").read_text(
                    encoding="utf-8"
                )
            )
            if (manifest["rows"], manifest["cols"]) != (512, 512):
                raise ValueError("Wrong size")
        except (OSError, ValueError, KeyError) as exc:
            raise DemoError(
                "Expected a 512x512 synthetic-01 landscape in WILDFIRE_LANDSCAPES_DIR"
            ) from exc
        data = runtime.path / "postgres"
        if not data.exists():
            run(
                [
                    str(pg_bin / "initdb"),
                    "-D",
                    str(data),
                    "-A",
                    "trust",
                    "-U",
                    "postgres",
                    "--encoding=UTF8",
                    "--locale=C",
                ],
                "initdb",
            )
        options = f"-h 127.0.0.1 -p {db_port}"
        if os.name != "nt":
            import shlex

            options += " -k " + shlex.quote(str(runtime.path))
        try:
            run(
                [
                    str(pg_bin / "pg_ctl"),
                    "-D",
                    str(data),
                    "-l",
                    str(logs / "postgres.log"),
                    "-o",
                    options,
                    "-w",
                    "-t",
                    "20",
                    "start",
                ],
                "database-start",
                timeout=25,
            )
        finally:
            # Even if pg_ctl's readiness check fails, track a child it already started.
            pid_file = data / "postmaster.pid"
            if pid_file.exists():
                pid = int(pid_file.read_text().splitlines()[0])
                process = psutil.Process(pid)
                if database_matches(process.cmdline(), data):
                    runtime.state["processes"]["database"] = process_record(pid)
                    runtime.save()
        database_url = f"postgresql://postgres@127.0.0.1:{db_port}/postgres"
        check_database(database_url)
        env.update(
            {
                "WILDFIRE_DATABASE_URL": database_url,
                "WILDFIRE_ENV": "development",
                "WILDFIRE_ENGINE_BIN": str(engine),
                "WILDFIRE_ENGINE_CONFIG": str(repository / "config/spread_model.yaml"),
                "WILDFIRE_LANDSCAPES_DIR": str(landscape_root),
                "WILDFIRE_EXTRA_LANDSCAPES_DIRS": extra_landscape_roots(env, repository),
                "WILDFIRE_RUNS_DIR": str(runtime.path / "outputs"),
                "WILDFIRE_CORS_ORIGINS": web_url,
                "VITE_API_BASE_URL": api_url,
            }
        )
        # A CPU run of the 1,000-step cap takes about 215 s (docs/runbook.md); .env may override.
        env.setdefault("WILDFIRE_ENGINE_TIMEOUT_S", "240")
        run([str(python), "-m", "wildfirebg_api.queue"], "migrate")
        spawn(
            [
                str(python),
                "-m",
                "uvicorn",
                "wildfirebg_api.main:app",
                "--no-proxy-headers",
                "--host",
                "127.0.0.1",
                "--port",
                str(api_port),
            ],
            "api",
        )
        spawn([str(python), "-m", "wildfirebg_api.worker"], "worker")
        spawn(
            [
                node,
                str(vite),
                str(repository / "web"),
                "--host",
                "127.0.0.1",
                "--port",
                str(web_port),
                "--strictPort",
            ],
            "web",
        )
        wait_url(api_url + "/v1/health")
        wait_url(web_url)
        exited = [
            name
            for name, record in runtime.state["processes"].items()
            if not owned_process(record)
        ]
        if exited:
            raise DemoError(
                "Demo processes exited during startup: " + ", ".join(exited)
            )
        runtime.save()
        print(
            f"Demo ready: {web_url}\nHealth: {api_url}/v1/health\nEngine: {version}"
        )
        print(
            "PostgreSQL 16 is private to runs/local-demo and listens only on 127.0.0.1."
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("start", "stop", "reset", "status"))
    parser.add_argument(
        "--keep-data", action="store_true", help="Keep owned data on stop"
    )
    args = parser.parse_args()
    repository = Path(__file__).resolve().parents[2]
    try:
        if args.command == "start":
            start(repository)
        elif args.command in ("stop", "reset"):
            Runtime(repository).stop(
                keep_data=args.keep_data and args.command == "stop"
            )
            print(
                "Demo stopped. "
                + (
                    "Data retained."
                    if args.keep_data and args.command == "stop"
                    else "Owned runtime data removed."
                )
            )
        else:
            runtime = Runtime(repository)
            if not runtime.path.exists():
                print("Demo is stopped.")
                return 1
            runtime.validate_owner()
            if not runtime.state.get("processes") or not all(
                owned_process(record) for record in runtime.state["processes"].values()
            ):
                raise DemoError(
                    "Demo is not running; use stop/reset to remove retained data"
                )
            wait_url(runtime.state["api_url"] + "/v1/health", timeout=3)
            print("Demo healthy: " + runtime.state["web_url"])
        return 0
    except (DemoError, OSError, ValueError, psutil.Error) as exc:
        print(f"Demo error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
