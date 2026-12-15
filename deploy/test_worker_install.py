# SPDX-License-Identifier: GPL-3.0-or-later
"""Check the homelab installer without a GPU, database or running user service."""

import os
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlsplit

WORKER = Path(__file__).with_name("worker")
INSTALLER = WORKER / "install.sh"
UNIT = WORKER / "wildfirebg-worker.service"
EXAMPLE = WORKER / "worker.env.example"
GIT_BASH = Path("C:/Program Files/Git/bin/bash.exe")
BASH = str(GIT_BASH) if GIT_BASH.exists() else shutil.which("bash")
SYSTEMD_ANALYZE = shutil.which("systemd-analyze")


class WorkerInstallTests(unittest.TestCase):
    @unittest.skipUnless(BASH, "bash required")
    def test_installer_bash_syntax(self):
        subprocess.run([BASH, "-n", INSTALLER.as_posix()], check=True)

    def test_user_unit(self):
        unit = UNIT.read_text(encoding="utf-8")
        lines = unit.splitlines()
        for setting in (
            "[Unit]",
            "After=network-online.target",
            "StartLimitIntervalSec=0",
            "[Service]",
            "EnvironmentFile=%h/.config/wildfirebg/worker.env",
            "Environment=WILDFIRE_ENGINE_DEVICE=auto",
            "Environment=WILDFIRE_WORKER_NAME=homelab-gtx1660",
            'Environment="WILDFIRE_WORKER_PUBLIC_NAME=Homelab GTX 1660"',
            "Environment=WILDFIRE_WORKER_CLAIM_DELAY_S=0",
            "Environment=WILDFIRE_ENGINE_TIMEOUT_S=135",
            "Environment=WILDFIRE_ENGINE_BIN=%h/.local/state/wildfirebg/build-sm75/wildfire-sim",
            "Environment=WILDFIRE_ENGINE_CONFIG=%h/WildfireBG/config/spread_model.yaml",
            "Environment=WILDFIRE_LANDSCAPES_DIR=%h/.local/state/wildfirebg/landscapes",
            "Environment=WILDFIRE_RUNS_DIR=%h/.local/state/wildfirebg/runs",
            "Environment=LD_LIBRARY_PATH=%h/cuda-12.9/lib64",
            "ExecStart=%h/.local/share/wildfirebg/venv/bin/python -m wildfirebg_api.worker",
            "Restart=always",
            "RestartSec=5s",
            "[Install]",
            "WantedBy=default.target",
        ):
            self.assertIn(setting, lines)
        self.assertIn("Environment=PATH=%h/cuda-12.9/bin:", unit)
        self.assertNotIn("WILDFIRE_DATABASE_URL=", unit)
        self.assertNotIn("postgresql://", unit)
        self.assertNotRegex(unit, r"(?m)^(User|Group)=")

    def test_env_example_contains_only_placeholder_connection(self):
        assignments = [
            line
            for line in EXAMPLE.read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#")
        ]
        [(key, uri)] = [line.split("=", 1) for line in assignments]
        self.assertEqual(key, "WILDFIRE_DATABASE_URL")
        connection = urlsplit(uri)
        self.assertEqual(connection.scheme, "postgresql")
        self.assertEqual(connection.username, "wildfire_worker")
        self.assertEqual(connection.password, "REPLACE_WORKER_PASSWORD")
        self.assertEqual(connection.hostname, "replace_tailnet_address")
        self.assertEqual(connection.port, 5432)
        self.assertEqual(connection.path, "/wildfire")
        self.assertFalse(connection.query or connection.fragment)

    def test_installer_does_not_escalate_or_print_credentials(self):
        script = INSTALLER.read_text(encoding="utf-8")
        self.assertNotRegex(script, r"\bsudo\b")
        self.assertNotRegex(
            script, r"(?im)^\s*(?:echo|printf)\b[^\n]*\$[^\n]*(?:password|database_url)"
        )

    @unittest.skipUnless(BASH, "bash required")
    def test_start_refuses_placeholder(self):
        example = EXAMPLE.read_text(encoding="utf-8")
        for config_text in (
            example,
            example.replace("REPLACE_WORKER_PASSWORD", "TEST_PASSWORD_PLACEHOLDER"),
            example.replace("REPLACE_TAILNET_ADDRESS", "tailnet.example.invalid"),
        ):
            with self.subTest(), tempfile.TemporaryDirectory() as temp:
                home = Path(temp)
                config = home / ".config" / "wildfirebg"
                config.mkdir(parents=True)
                env_file = config / "worker.env"
                env_file.write_bytes(config_text.encode())
                result = subprocess.run(
                    [BASH, INSTALLER.as_posix(), "--start"],
                    env=dict(os.environ, HOME=home.as_posix()),
                    capture_output=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                )
                output = result.stdout + result.stderr
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Replace the placeholders", output)
                self.assertNotIn("TEST_PASSWORD_PLACEHOLDER", output)
                self.assertNotIn("postgresql://", output)
                self.assertEqual(env_file.read_bytes(), config_text.encode())

    @unittest.skipUnless(BASH, "bash required")
    def test_boot_condition_waits_for_configuration(self):
        (condition,) = [
            line.removeprefix("ExecCondition=")
            for line in UNIT.read_text(encoding="utf-8").splitlines()
            if line.startswith("ExecCondition=")
        ]
        _, flag, script = shlex.split(condition)
        uri = next(
            line.split("=", 1)[1]
            for line in EXAMPLE.read_text(encoding="utf-8").splitlines()
            if line.startswith("WILDFIRE_DATABASE_URL=")
        )
        configured_uri = uri.replace("REPLACE_WORKER_PASSWORD", "TEST_PASSWORD_PLACEHOLDER")
        configured_uri = configured_uri.replace(
            "REPLACE_TAILNET_ADDRESS", "tailnet.example.invalid"
        )
        for value, expected in (("", 1), (uri, 1), (configured_uri, 0)):
            result = subprocess.run(
                [BASH, flag, script.replace("$$", "$")],
                env=dict(os.environ, WILDFIRE_DATABASE_URL=value),
                check=False,
            )
            self.assertEqual(result.returncode, expected)

    @unittest.skipUnless(SYSTEMD_ANALYZE, "systemd-analyze required")
    def test_systemd_user_unit_verify(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            unit = directory / UNIT.name
            # Verification needs an executable even off-host. The exact venv path is tested above.
            unit.write_text(
                UNIT.read_text(encoding="utf-8").replace(
                    "%h/.local/share/wildfirebg/venv/bin/python", "/usr/bin/true"
                ),
                encoding="utf-8",
            )
            runtime_dir = directory / "runtime"
            runtime_dir.mkdir(mode=0o700)
            result = subprocess.run(
                [SYSTEMD_ANALYZE, "--user", "verify", str(unit)],
                env=dict(os.environ, XDG_RUNTIME_DIR=str(runtime_dir)),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(UNIT.name, result.stderr)
