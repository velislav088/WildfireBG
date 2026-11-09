# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the installed hook contract without a real job or credentials."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(shutil.which("pwsh"), "PowerShell 7 required")
class RunnerGuardTests(unittest.TestCase):
    def test_event_allowlist(self) -> None:
        hook = Path(__file__).with_name("gpu_runner_guard.ps1").resolve()
        with tempfile.TemporaryDirectory() as directory:
            event_path = Path(directory) / "event.json"
            valid = {"repository": {"full_name": "velislav088/WildfireBG"},
                     "ref": "refs/heads/main"}
            cases = [
                ("push", "refs/heads/main", valid, True),
                ("pull_request", "refs/pull/1/merge", valid, False),
                ("pull_request_target", "refs/heads/main", valid, False),
                ("workflow_dispatch", "refs/heads/main", valid, False),
                ("push", "refs/heads/feature", valid, False),
                ("push", "refs/heads/main", valid | {"ref": "refs/heads/feature"}, False),
                ("push", "refs/heads/main", valid | {"pull_request": {}}, False),
                ("push", "refs/heads/main",
                 valid | {"repository": {"full_name": "outsider/fork"}}, False),
            ]
            for event, ref, payload, allowed in cases:
                with self.subTest(event=event, ref=ref, payload=payload):
                    event_path.write_text(json.dumps(payload))
                    result = subprocess.run(
                        ["pwsh", "-NoProfile", "-File", str(hook)],
                        env=os.environ | {"GITHUB_EVENT_NAME": event, "GITHUB_REF": ref,
                                          "GITHUB_REPOSITORY": "velislav088/WildfireBG",
                                          "GITHUB_EVENT_PATH": str(event_path)},
                        capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode == 0, allowed, result.stderr)


if __name__ == "__main__":
    unittest.main()
