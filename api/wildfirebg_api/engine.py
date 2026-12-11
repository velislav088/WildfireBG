# SPDX-License-Identifier: GPL-3.0-or-later
import json
import logging
import math
import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .run_time import CPU_MAX_STEPS


@dataclass(frozen=True)
class EngineResult:
    exit_code: int


class Engine(Protocol):
    def healthy(self) -> bool: ...

    def version(self) -> str | None: ...

    def run(
        self, request: dict, landscape_dir: Path, out_dir: Path, max_steps: int | None = None
    ) -> EngineResult: ...


class SubprocessEngine:
    """Black-box CLI adapter; no engine imports or shell interpolation."""

    def __init__(
        self, binary: Path, config: Path, timeout_s: float = 120, *, device: str = "cpu"
    ) -> None:
        if not math.isfinite(timeout_s) or timeout_s <= 0:
            raise ValueError("Engine timeout must be positive and finite")
        if device not in ("cpu", "cuda", "auto"):
            raise ValueError("Engine device must be cpu, cuda, or auto")
        self.binary = binary.resolve()
        self.config = config.resolve()
        self.timeout_s = timeout_s
        self.cwd = self.config.parent
        self.device = device

    @staticmethod
    def cuda_unavailable(summary: bytes) -> bool:
        try:
            value = json.loads(summary)
            message = value.get("message", "")
            return (
                value.get("error") == "engine_error"
                and value.get("exit_code") == 5
                and isinstance(message, str)
                and (
                    message == "cuda: no CUDA device found"
                    or message.startswith("cuda: this engine was built without CUDA support")
                )
            )
        except (ValueError, AttributeError):
            return False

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

    def run(
        self, request: dict, landscape_dir: Path, out_dir: Path, max_steps: int | None = None
    ) -> EngineResult:
        """Run the engine once. ``max_steps``: the operator cap, ``--max-steps`` (ADR-0029)."""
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
        if max_steps is not None:
            command += ["--max-steps", str(int(max_steps))]
        logger = logging.getLogger(__name__)
        devices = ("cuda", "cpu") if self.device == "auto" else (self.device,)
        if self.device == "auto" and request.get("max_steps", 0) > CPU_MAX_STEPS:
            # A long run never falls back to the CPU (ADR-0029 item 13): it fails instead.
            devices = ("cuda",)
        deadline = time.monotonic() + self.timeout_s
        try:
            with (out.parent / f"{out.name}.engine.log").open("wb") as stderr:
                for device in devices:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise subprocess.TimeoutExpired(command, self.timeout_s)
                    result = subprocess.run(
                        [*command, "--device", device],
                        shell=False,
                        cwd=self.cwd,
                        env=self.environment(),
                        stderr=stderr,
                        stdout=subprocess.PIPE,
                        timeout=remaining,
                        check=False,
                    )
                    # Preserve both attempts, flushing before the next child writes.
                    stderr.write(result.stdout)
                    stderr.flush()
                    if (
                        len(devices) > 1
                        and device == "cuda"
                        and result.returncode == 5
                        and self.cuda_unavailable(result.stdout)
                    ):
                        logger.warning(
                            json.dumps(
                                {"event": "engine_cpu_fallback", "reason": "cuda_unavailable"}
                            )
                        )
                        continue
                    if result.returncode == 2:
                        logger.error(json.dumps({"event": "engine_validation_bug", "exit_code": 2}))
                    return EngineResult(exit_code=result.returncode)
        except subprocess.TimeoutExpired:
            # subprocess.run kills and waits for the child before raising.
            logger.error(json.dumps({"event": "engine_timeout"}))
            return EngineResult(exit_code=5)
        raise AssertionError("Device attempts exhausted without a result")
