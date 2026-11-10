# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the installed hook contract without a real job or credentials."""

import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path


@unittest.skipUnless(shutil.which("pwsh"), "PowerShell 7 required")
class RunnerGuardTests(unittest.TestCase):
    def test_event_allowlist(self) -> None:
        hook = Path(__file__).with_name("gpu_runner_guard.ps1").resolve()
        with tempfile.TemporaryDirectory() as directory:
            event_path = Path(directory) / "event.json"
            valid = {
                "repository": {"full_name": "velislav088/WildfireBG"},
                "ref": "refs/heads/main",
            }
            cases = [
                ("push", "refs/heads/main", valid, True),
                ("pull_request", "refs/pull/1/merge", valid, False),
                ("pull_request_target", "refs/heads/main", valid, False),
                ("workflow_dispatch", "refs/heads/main", valid, False),
                ("push", "refs/heads/feature", valid, False),
                (
                    "push",
                    "refs/heads/main",
                    valid | {"ref": "refs/heads/feature"},
                    False,
                ),
                ("push", "refs/heads/main", valid | {"pull_request": {}}, False),
                (
                    "push",
                    "refs/heads/main",
                    valid | {"repository": {"full_name": "outsider/fork"}},
                    False,
                ),
            ]
            for event, ref, payload, allowed in cases:
                with self.subTest(event=event, ref=ref, payload=payload):
                    event_path.write_text(json.dumps(payload))
                    result = subprocess.run(
                        ["pwsh", "-NoProfile", "-File", str(hook)],
                        env=os.environ
                        | {
                            "GITHUB_EVENT_NAME": event,
                            "GITHUB_REF": ref,
                            "GITHUB_REPOSITORY": "velislav088/WildfireBG",
                            "GITHUB_EVENT_PATH": str(event_path),
                            "RUNNER_WORKSPACE": "",
                        },
                        check=False,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(result.returncode == 0, allowed, result.stderr)


@unittest.skipUnless(
    os.name == "nt" and shutil.which("pwsh"), "Windows runner process test"
)
class RunnerGuardProcessTests(unittest.TestCase):
    def test_rejection_stops_worker_before_an_always_followup(self) -> None:
        hook = Path(__file__).with_name("gpu_runner_guard.ps1").resolve()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "bin").mkdir()
            executable = root / "bin/Runner.Worker.exe"
            source = root / "Worker.cs"
            source.write_text("""// SPDX-License-Identifier: GPL-3.0-or-later
using System;
using System.Diagnostics;
using System.IO;
public class WorkerHarness {
    public static int Main(string[] args) {
        var start = new ProcessStartInfo(args[2], "-NoProfile -File \\\"" + args[0] + "\\\"");
        start.UseShellExecute = false;
        var hook = Process.Start(start);
        hook.WaitForExit();
        // Model an always() continuation, even when the hook exits nonzero.
        File.WriteAllText(args[1], "followup executed");
        return 0;
    }
}
""")
            compiler = root / "compile.ps1"
            compiler.write_text(
                "param($SourcePath, $OutputPath)\n"
                "Add-Type -Path $SourcePath -OutputAssembly $OutputPath -OutputType ConsoleApplication\n"
            )
            compiled = subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-File",
                    str(compiler),
                    str(source),
                    str(executable),
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(compiled.returncode, 0, compiled.stdout + compiled.stderr)
            payload = root / "event.json"
            valid = json.dumps(
                {
                    "repository": {"full_name": "velislav088/WildfireBG"},
                    "ref": "refs/heads/main",
                }
            )
            cases = [
                ("accepted", "push", valid, True, "pwsh.exe"),
                ("rejected", "pull_request", valid, False, "pwsh.exe"),
                ("malformed", "push", "{", False, "pwsh.exe"),
                ("unreadable", "push", None, False, "pwsh.exe"),
                ("fallback", "pull_request", valid, False, "powershell.exe"),
            ]
            for name, event, data, allowed, shell in cases:
                with self.subTest(name=name):
                    if data is None:
                        payload.unlink()
                    else:
                        payload.write_text(data)
                    marker = root / (name + ".txt")
                    result = subprocess.run(
                        [str(executable), str(hook), str(marker), shell],
                        env=os.environ
                        | {
                            "GITHUB_EVENT_NAME": event,
                            "GITHUB_REF": "refs/heads/main",
                            "GITHUB_REPOSITORY": "velislav088/WildfireBG",
                            "GITHUB_EVENT_PATH": str(payload),
                            "RUNNER_WORKSPACE": str(root / "_work/WildfireBG"),
                        },
                        check=False,
                        capture_output=True,
                        text=True,
                        timeout=20,
                    )
                    self.assertEqual(
                        marker.exists(), allowed, result.stdout + result.stderr
                    )
                    if allowed:
                        self.assertEqual(result.returncode, 0)
                    else:
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn("terminating its worker", result.stdout)

            # If discovery fails, the hook must stay blocked, not return failure
            # to a worker that can still run an always() step.
            marker = root / "undiscoverable.txt"
            process = subprocess.Popen(
                [str(executable), str(hook), str(marker), "pwsh.exe"],
                env=os.environ
                | {
                    "GITHUB_EVENT_NAME": "pull_request",
                    "GITHUB_REF": "refs/heads/main",
                    "GITHUB_REPOSITORY": "velislav088/WildfireBG",
                    "GITHUB_EVENT_PATH": str(payload),
                    "RUNNER_WORKSPACE": str(root / "wrong/_work/repo"),
                },
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            try:
                time.sleep(2)
                self.assertIsNone(
                    process.poll(), "Guard returned control after discovery failure"
                )
                self.assertFalse(marker.exists())
            finally:
                # Only this test-created helper and its child hook are disposable.
                subprocess.run(
                    ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                    check=False,
                    capture_output=True,
                )
                process.communicate(timeout=10)


if __name__ == "__main__":
    unittest.main()
