# SPDX-License-Identifier: GPL-3.0-or-later
"""The model version of the engine config, which pins each run to one model (ADR-0029)."""

import hashlib
import os
from pathlib import Path
from uuid import uuid4

import yaml


def read_model_version(config: Path) -> str:
    """Return ``model_version`` from the spread-model config, or raise ``ValueError``.

    Only the file name goes into the message: deployment paths stay out of logs.
    """
    data = yaml.safe_load(Path(config).read_text(encoding="utf-8"))
    value = data.get("model_version") if isinstance(data, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"model_version missing in {Path(config).name}")
    return value.strip()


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
