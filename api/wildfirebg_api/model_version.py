# SPDX-License-Identifier: GPL-3.0-or-later
"""The model version of the engine config, which pins each run to one model (ADR-0029)."""

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import yaml

from .run_time import TimeBasis, time_basis_from


def read_model_version(config: Path) -> str:
    """Return ``model_version`` from the spread-model config, or raise ``ValueError``.

    Only the file name goes into the message: deployment paths stay out of logs.
    """
    return model_version_from(
        yaml.safe_load(Path(config).read_text(encoding="utf-8")), Path(config).name
    )


def model_version_from(data: object, name: str) -> str:
    value = data.get("model_version") if isinstance(data, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"model_version missing in {name}")
    return value.strip()


@dataclass(frozen=True)
class ModelConfig:
    """What the API and a worker take from one engine config: the model and its step."""

    model_version: str
    time_basis: TimeBasis


def read_model_config(config: Path) -> ModelConfig:
    """Read the model version and the time basis from one read of the config, or raise
    ``ValueError``. One read keeps the two from different versions of the file (ADR-0029)."""
    data = yaml.safe_load(Path(config).read_text(encoding="utf-8"))
    name = Path(config).name
    return ModelConfig(model_version_from(data, name), time_basis_from(data, name))


def snapshot_engine_config(config: Path, directory: Path) -> Path:
    """Copy the engine config into ``directory`` and return the copy's path.

    A worker declares the model of this copy and runs the engine with it, so replacing the
    original file (a ``git pull`` in a native worker's checkout) cannot change the model under a
    running worker: the new model takes effect at the next start (ADR-0029). The name comes from
    the content's SHA-256, so workers that share ``directory`` and the same config share one file.
    """
    data = Path(config).read_bytes()
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"engine-config-{hashlib.sha256(data).hexdigest()[:16]}.yaml"
    if not target.is_file() or target.read_bytes() != data:
        partial = directory / f".{target.name}.{uuid4().hex}.partial"
        partial.write_bytes(data)
        os.replace(partial, target)
    return target
