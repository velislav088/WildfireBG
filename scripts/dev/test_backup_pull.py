# SPDX-License-Identifier: GPL-3.0-or-later
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).parent / "backup_pull.ps1"
SCRIPT = SCRIPT_PATH.read_text(encoding="utf-8")


def test_script_has_spdx_header_and_defaults() -> None:
    assert SCRIPT.startswith("# SPDX-License-Identifier: GPL-3.0-or-later")
    assert "[string]$Remote = $(if ($env:WILDFIRE_HOMELAB_SSH) { $env:WILDFIRE_HOMELAB_SSH } else { 'homelab' })" in SCRIPT
    assert "[int]$Keep = 14" in SCRIPT
    assert "[ValidateSet('pull', 'install-task', 'remove-task', 'show-task-args')][string]$Command = 'pull'" in SCRIPT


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


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["powershell.exe", "-NoProfile", "-File", str(SCRIPT_PATH), *args],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.skipif(shutil.which("powershell.exe") is None, reason="needs Windows PowerShell")
def test_task_arguments_escape_trailing_backslash_and_spaces() -> None:
    result = _run("show-task-args", "-Destination", "C:\\Backup Folder\\", "-Keep", "14")
    assert result.returncode == 0, result.stderr
    assert r'-Destination "C:\Backup Folder\\" -Keep 14' in result.stdout


@pytest.mark.skipif(shutil.which("powershell.exe") is None, reason="needs Windows PowerShell")
def test_keep_below_one_is_rejected_before_any_work(tmp_path: Path) -> None:
    for keep in ("0", "-3"):
        result = _run("pull", "-Keep", keep, "-Destination", str(tmp_path / "x"))
        assert result.returncode != 0
        assert not (tmp_path / "x").exists()


def test_remote_dir_is_validated_and_quoted() -> None:
    assert "'^[A-Za-z0-9._~/-]+$'" in SCRIPT
    assert "remote listing is empty; nothing pruned" in SCRIPT
    assert SCRIPT.index("remote listing is empty") < SCRIPT.index("Remove-Item")
