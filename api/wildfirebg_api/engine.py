# SPDX-License-Identifier: GPL-3.0-or-later
import json
import logging
import math
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class EngineResult:
    exit_code: int


class Engine(Protocol):
    def healthy(self) -> bool: ...

    def version(self) -> str | None: ...

    def run(self, request: dict, landscape_dir: Path, out_dir: Path) -> EngineResult: ...


class SubprocessEngine:
    """Black-box CPU CLI adapter; no engine imports or shell interpolation."""

    def __init__(self, binary: Path, config: Path, timeout_s: float = 120) -> None:
        if not math.isfinite(timeout_s) or timeout_s <= 0:
            raise ValueError("Engine timeout must be positive and finite")
        self.binary = binary.resolve()
        self.config = config.resolve()
        self.timeout_s = timeout_s
        self.cwd = self.config.parent

    @staticmethod
    def environment() -> dict[str, str]:
        allowed = ("SYSTEMROOT", "WINDIR", "PATH", "TEMP", "TMP", "LANG", "LC_ALL")
        return {key: os.environ[key] for key in allowed if key in os.environ}

    def healthy(self) -> bool:
        return self.version() is not None

    def version(self) -> str | None:
        try:
            result = subprocess.run(
                [str(self.binary), "--version"],
                shell=False,
                cwd=self.cwd,
                env=self.environment(),
                capture_output=True,
                timeout=min(self.timeout_s, 5),
                check=False,
            )
            if result.returncode:
                return None
            value = json.loads(result.stdout).get("engine_version")
            return value if isinstance(value, str) and value else None
        except (OSError, ValueError, AttributeError, subprocess.TimeoutExpired):
            return None

    def run(self, request: dict, landscape_dir: Path, out_dir: Path) -> EngineResult:
        out = out_dir.resolve()
        # Request/log are siblings of the empty engine output directory, under
        # the generated run id. Writing either inside --out would violate v1.
        request_path = out.parent / f"{out.name}.request.json"
        request_path.write_text(json.dumps(request), encoding="utf-8")
        command = [
            str(self.binary),
            "run",
            "--config",
            str(self.config),
            "--request",
            str(request_path),
            "--landscape",
            str(landscape_dir.resolve()),
            "--out",
            str(out),
        ]
        logger = logging.getLogger(__name__)
        try:
            with (out.parent / f"{out.name}.engine.log").open("wb") as stderr:
                result = subprocess.run(
                    command,
                    shell=False,
                    cwd=self.cwd,
                    env=self.environment(),
                    stderr=stderr,
                    stdout=subprocess.PIPE,
                    timeout=self.timeout_s,
                    check=False,
                )
                # Keep the engine's original summary/error name in the private log.
                stderr.write(result.stdout)
            if result.returncode == 2:
                logger.error(json.dumps({"event": "engine_validation_bug", "exit_code": 2}))
            return EngineResult(exit_code=result.returncode)
        except subprocess.TimeoutExpired:
            # subprocess.run kills and waits for the child before raising.
            logger.error(json.dumps({"event": "engine_timeout"}))
            return EngineResult(exit_code=5)
