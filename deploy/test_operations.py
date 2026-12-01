# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise failed-backup retention and release refusal without a Docker daemon."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parent
GIT_BASH = Path("C:/Program Files/Git/bin/bash.exe")
BASH = str(GIT_BASH) if GIT_BASH.exists() else shutil.which("bash")


@unittest.skipUnless(BASH, "bash required")
class OperationTests(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "executable shell PATH stub needs POSIX")
    def test_wrapper_preserves_stdin_for_restore(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copy(ROOT / "compose.sh", root / "compose.sh")
            docker = root / "docker"
            docker.write_text(
                '#!/usr/bin/env bash\ncase "$*" in *run*) cat >/dev/null;; *exec*) cat;; esac\n'
            )
            docker.chmod(0o755)
            result = subprocess.run(
                [
                    BASH,
                    str(root / "compose.sh"),
                    "exec",
                    "-T",
                    "postgres",
                    "pg_restore",
                ],
                input=b"dump-bytes",
                capture_output=True,
                check=False,
                env=dict(
                    os.environ,
                    WILDFIRE_ENGINE_COMMIT="1234567",
                    PATH=str(root) + os.pathsep + os.environ["PATH"],
                ),
            )
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b"dump-bytes")

    def test_failed_backup_keeps_all_old_backups_and_no_partial_dump(self):
        self.check_backup(fail=True)

    def test_successful_backup_keeps_seven_compressed_dumps(self):
        self.check_backup(fail=False)

    def check_backup(self, fail: bool):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            deploy = root / "deploy"
            deploy.mkdir()
            backups = root / "backups"
            backups.mkdir()
            for index in range(8):
                (backups / f"wildfire-2000010{index}.dump").write_bytes(b"old")
            shutil.copy(ROOT / "backup.sh", deploy / "backup.sh")
            (deploy / "compose.sh").write_text(
                "#!/usr/bin/env bash\nset -eu\n"
                'if [[ "$*" == *pg_dump* ]]; then\n'
                '  printf "compressed-dump"\n'
                '  if [[ "${FAIL_DUMP:-}" == 1 ]]; then exit 1; fi\n'
                "else cat >/dev/null; fi\n"
            )
            env = dict(
                os.environ,
                WILDFIRE_BACKUP_DIR=backups.as_posix(),
                FAIL_DUMP="1" if fail else "",
            )
            result = subprocess.run(
                [BASH, (deploy / "backup.sh").as_posix()],
                env=env,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode != 0, fail, result.stderr.decode())
            self.assertEqual(len(list(backups.glob("*.dump"))), 8 if fail else 7)
            self.assertEqual(list(backups.glob(".backup-*")), [])

    def test_update_builds_before_it_stops_the_site(self):
        text = (ROOT / "update.sh").read_text(encoding="utf-8")
        self.assertLess(
            text.index('compose.sh" build'), text.index("stop api worker-cpu")
        )
        self.assertIn("deploy/docker-compose.yml", text)

    def test_postgres_health_check_uses_tcp(self):
        compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        self.assertIn("pg_isready -h 127.0.0.1", compose)

    def test_update_refuses_non_tag_input_without_running_docker(self):
        for ref in ("main", "HEAD", "v../main", "vtag:evil"):
            result = subprocess.run(
                [BASH, (ROOT / "update.sh").as_posix(), ref],
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"Usage:", result.stderr)


if __name__ == "__main__":
    unittest.main()
