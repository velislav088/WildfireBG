# SPDX-License-Identifier: GPL-3.0-or-later
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class EngineResult:
    exit_code: int


class Engine(Protocol):
    def healthy(self) -> bool: ...

    def run(self, request: dict, landscape_dir: Path, out_dir: Path) -> EngineResult: ...


class UnavailableEngine:
    """Production stub until T-006; FakeEngine belongs exclusively to tests."""

    def healthy(self) -> bool:
        return False

    def run(self, request: dict, landscape_dir: Path, out_dir: Path) -> EngineResult:
        raise RuntimeError("Real engine adapter is not installed (T-006)")
