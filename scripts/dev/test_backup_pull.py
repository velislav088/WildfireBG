# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path

SCRIPT = (Path(__file__).parent / "backup_pull.ps1").read_text(encoding="utf-8")


def test_script_has_spdx_header_and_defaults() -> None:
    assert SCRIPT.startswith("# SPDX-License-Identifier: GPL-3.0-or-later")
    assert "[string]$Remote = 'velislav@homelab'" in SCRIPT
    assert "[int]$Keep = 14" in SCRIPT
    assert "[ValidateSet('pull', 'install-task', 'remove-task')][string]$Command = 'pull'" in SCRIPT


def test_install_task_is_per_user_with_two_triggers() -> None:
    assert "New-ScheduledTaskTrigger -Daily -At '04:00'" in SCRIPT
    assert "New-ScheduledTaskTrigger -AtLogOn" in SCRIPT
    assert "-LogonType Interactive -RunLevel Limited" in SCRIPT
    for flag in ("-StartWhenAvailable", "-AllowStartIfOnBatteries", "-DontStopIfGoingOnBatteries"):
        assert flag in SCRIPT
    assert "-Minutes 10" in SCRIPT
    assert "$TaskName = 'WildfireBG backup pull'" in SCRIPT


def test_remove_task_treats_a_missing_task_as_success() -> None:
    assert SCRIPT.index("Get-ScheduledTask") < SCRIPT.index("Unregister-ScheduledTask")
    assert "not installed" in SCRIPT


def test_pull_is_safe_to_interrupt() -> None:
    assert "BatchMode=yes" in SCRIPT and "ConnectTimeout=20" in SCRIPT
    assert '"$target.part"' in SCRIPT and "Move-Item" in SCRIPT
    assert "exit 1" in SCRIPT
