# SPDX-License-Identifier: GPL-3.0-or-later
"""Execute the workflow's GPU input gate against real Git history."""

import os
from pathlib import Path
import subprocess
import tempfile
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github/workflows/ci.yml"
BASH = (
    str(Path(os.environ.get("PROGRAMFILES", "C:/Program Files")) / "Git/bin/bash.exe")
    if os.name == "nt"
    else "bash"
)


class GpuInputGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Gate test")
        self.git("config", "user.email", "gate@example.invalid")
        self.git("config", "core.renames", "true")
        self.write("sim/input.cpp", "engine input\n")
        self.write("docs/note.md", "documentation\n")
        self.base = self.commit()

    def git(self, *args):
        return subprocess.check_output(
            ["git", *args], cwd=self.repo, text=True, stderr=subprocess.PIPE
        ).strip()

    def write(self, path, content):
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def gate(self, base=None, event="push"):
        # Run the actual workflow step, rather than a copy of its path matcher.
        workflow = WORKFLOW.read_text(encoding="utf-8")
        step = workflow.split("        id: gpu\n", 1)[1]
        script = textwrap.dedent(
            step.split("        run: |\n", 1)[1].split("\n      - ", 1)[0]
        )
        output = self.repo / "gate-output"
        output.unlink(missing_ok=True)
        env = dict(os.environ, GITHUB_EVENT_NAME=event, GITHUB_SHA=self.git("rev-parse", "HEAD"),
                   BEFORE_SHA=self.base if base is None else base,
                   BASE_SHA=self.base if base is None else base,
                   GITHUB_OUTPUT=output.as_posix())
        subprocess.run([BASH, "-e", "-c", script], cwd=self.repo, env=env,
                       check=True, capture_output=True, text=True)
        return output.read_text(encoding="utf-8").strip()

    def test_rename_out_of_engine_still_requires_gpu(self):
        self.git("mv", "sim/input.cpp", "docs/input.cpp")
        self.commit()
        self.assertEqual(self.gate(), "changed=true")

    def test_docs_only_and_empty_diff_skip_gpu(self):
        self.assertEqual(self.gate(), "changed=false")
        self.write("docs/note.md", "updated documentation\n")
        self.commit()
        self.assertEqual(self.gate(), "changed=false")

    def test_engine_input_paths_require_gpu_on_push_and_pr(self):
        for path in ("sim/new.cpp", "config/model.yaml", "scripts/data/generate.py",
                     "scripts/ci/gpu_runner_guard.ps1", "data/landscapes/test/manifest.json"):
            with self.subTest(path=path):
                self.write(path, "changed\n")
                self.commit()
                self.assertEqual(self.gate(), "changed=true")
                self.assertEqual(self.gate(event="pull_request"), "changed=true")
                self.base = self.git("rev-parse", "HEAD")

    def test_unknown_bases_fail_safe(self):
        for base in ("", "0" * 40, "f" * 40):
            with self.subTest(base=base):
                self.assertEqual(self.gate(base=base), "changed=true")


if __name__ == "__main__":
    unittest.main()
