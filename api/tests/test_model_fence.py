# SPDX-License-Identifier: GPL-3.0-or-later
"""The rollout fence of ADR-0029: a worker computes only runs accepted for its own model."""

from pathlib import Path

import pytest

from wildfirebg_api.model_version import read_model_version

REPOSITORY_CONFIG = Path(__file__).resolve().parents[2] / "config" / "spread_model.yaml"


def test_read_model_version_returns_value(tmp_path: Path) -> None:
    config = tmp_path / "model.yaml"
    config.write_text('schema_version: 1\nmodel_version: "0.3-provisional"\n', encoding="utf-8")
    assert read_model_version(config) == "0.3-provisional"


@pytest.mark.parametrize("body", ["schema_version: 1\n", 'model_version: ""\n', "model_version: 3\n"])
def test_read_model_version_rejects_missing(tmp_path: Path, body: str) -> None:
    config = tmp_path / "model.yaml"
    config.write_text(body, encoding="utf-8")
    with pytest.raises(ValueError, match="model_version missing in model.yaml"):
        read_model_version(config)


def test_repository_config_has_model_version() -> None:
    assert read_model_version(REPOSITORY_CONFIG)
