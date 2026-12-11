# SPDX-License-Identifier: GPL-3.0-or-later
"""Real time per step (ADR-0029, items 1, 10, 11 and 13): the pure rules, without a database."""

import math
from pathlib import Path

import pytest

from wildfirebg_api import run_time
from wildfirebg_api.run_time import (
    TimeBasis,
    horizon_file,
    manifest_time,
    max_run_steps,
    read_time_basis,
    steps_for_minutes,
    within_run,
)

REPOSITORY_CONFIG = Path(__file__).resolve().parents[2] / "config" / "spread_model.yaml"

SCHEMA_2 = """schema_version: 2
model_version: "0.4-test"
time_basis: calibrated-0.4
step_s_per_m: 0.2
"""


def write(tmp_path: Path, text: str) -> Path:
    config = tmp_path / "model.yaml"
    config.write_text(text, encoding="utf-8")
    return config


def test_the_limits_are_named_constants() -> None:
    assert run_time.MAX_HORIZON_MIN == 720
    assert run_time.CPU_MAX_STEPS == 1000
    assert run_time.ENGINE_MAX_STEPS == 50000
    assert run_time.MAX_HORIZONS == 6
    assert run_time.LEGACY_TIME_STEP_S == 12
    assert run_time.LEGACY_TIME_BASIS == "approximate-grass-12s"


def test_schema_1_step_is_the_configs_time_step(tmp_path: Path) -> None:
    basis = read_time_basis(write(tmp_path, "schema_version: 1\ntime_step_s: 12\n"))
    assert basis == TimeBasis(schema_version=1, time_step_s=12.0, step_s_per_m=None)
    assert basis.step_s(30) == 12
    assert basis.step_s(60) == 12


def test_schema_2_step_scales_with_the_cell_as_the_engine_computes_it(tmp_path: Path) -> None:
    basis = read_time_basis(write(tmp_path, SCHEMA_2))
    assert basis.step_s(30) == 0.2 * 30  # the same double the engine writes to the manifest
    assert basis.step_s(60) == pytest.approx(12)


def test_the_repository_config_has_a_time_basis() -> None:
    assert read_time_basis(REPOSITORY_CONFIG).step_s(30) > 0


@pytest.mark.parametrize(
    "text",
    [
        "model_version: m1\n",
        "schema_version: 3\nstep_s_per_m: 0.2\n",
        "schema_version: 1\n",
        "schema_version: 1\ntime_step_s: 0\n",
        "schema_version: 1\ntime_step_s: .nan\n",
        "schema_version: 1\ntime_step_s: true\n",
        "schema_version: 1\ntime_step_s: '12'\n",
        "schema_version: 2\ntime_step_s: 12\n",
        "schema_version: 2\nstep_s_per_m: -0.2\n",
        "schema_version: true\ntime_step_s: 12\n",
        "- not a mapping\n",
    ],
)
def test_a_config_without_a_valid_time_basis_is_refused(tmp_path: Path, text: str) -> None:
    with pytest.raises(ValueError, match="model.yaml"):
        read_time_basis(write(tmp_path, text))


@pytest.mark.parametrize(
    "minutes,step,steps",
    [
        (180, 6.0, 1800),
        (180, 0.2 * 30, 1800),
        (720, 0.2 * 30, 7200),
        (720, 12.0, 3600),
        (1, 6.0, 10),
        (1, 7.0, 9),
        (100, 6.0, 1000),
        (180, 5.999999999, 1801),
        (720, 7.2, 6000),
    ],
)
def test_minutes_become_steps_rounded_up(minutes: int, step: float, steps: int) -> None:
    assert steps_for_minutes(minutes, step) == steps


def test_the_cap_is_twelve_hours_of_simulated_time() -> None:
    assert max_run_steps(0.2 * 30) == 7200
    assert max_run_steps(12.0) == 3600
    assert max_run_steps(0.2 * 60) == 3600
    # A step so short that 12 hours exceed the engine's schema maximum is held at that maximum.
    assert max_run_steps(0.5) == run_time.ENGINE_MAX_STEPS


def test_a_horizon_must_lie_within_the_run() -> None:
    assert within_run(180, 1800, 6.0)
    assert within_run(180, 1800, 0.2 * 30)
    assert not within_run(181, 1800, 6.0)
    assert within_run(1, 1, 60.0)
    assert not within_run(2, 1, 60.0)
    assert within_run(720, steps_for_minutes(720, 7.0), 7.0)


def test_horizon_file_names_follow_the_engine() -> None:
    assert horizon_file(180) == "burn_probability_180min.tif"


def test_a_manifest_before_the_adr_is_served_with_the_old_scale() -> None:
    old = {"schema_version": 1, "device": "cpu", "outputs": ["burn_probability.tif"]}
    assert manifest_time(old) == {
        "time_step_s": 12,
        "time_basis": "approximate-grass-12s",
        "outside_calibrated_domain": True,
    }


def test_a_new_manifest_is_served_as_the_engine_wrote_it() -> None:
    manifest = {
        "model_version": "0.4-calibrated",
        "time_step_s": 0.2 * 30,
        "time_basis": "calibrated-0.4",
        "outside_calibrated_domain": False,
    }
    assert manifest_time(manifest) == {
        "time_step_s": 0.2 * 30,
        "time_basis": "calibrated-0.4",
        "outside_calibrated_domain": False,
    }


@pytest.mark.parametrize("value", [None, 0, -6, "6", True, math.inf, math.nan, [6]], ids=repr)
def test_a_new_manifest_without_a_valid_step_has_no_time_fields(value: object) -> None:
    manifest = {
        "model_version": "0.4-calibrated",
        "time_basis": "calibrated-0.4",
        "outside_calibrated_domain": False,
    }
    if value is not None:
        manifest["time_step_s"] = value
    assert manifest_time(manifest) == {}


def test_other_invalid_time_fields_are_left_out_not_guessed() -> None:
    manifest = {
        "model_version": "m",
        "time_step_s": 6,
        "time_basis": "",
        "outside_calibrated_domain": 1,
    }
    assert manifest_time(manifest) == {"time_step_s": 6}


@pytest.mark.parametrize("manifest", [None, [], "text", 3])
def test_a_manifest_that_is_not_an_object_gives_nothing(manifest: object) -> None:
    assert manifest_time(manifest) == {}
