# SPDX-License-Identifier: GPL-3.0-or-later
"""The model version of the engine config, which pins each run to one model (ADR-0029)."""

from pathlib import Path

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
