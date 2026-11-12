# SPDX-License-Identifier: GPL-3.0-or-later
"""Container health checks; worker liveness is separate from run success."""

import sys
import urllib.request
from pathlib import Path

from wildfirebg_api.queue import Queue
from wildfirebg_api.settings import Settings

if sys.argv[1] == "api":
    with urllib.request.urlopen(
        "http://127.0.0.1:8000/v1/health", timeout=5
    ) as response:
        assert response.status == 200
else:
    assert b"wildfirebg_api.worker" in Path("/proc/1/cmdline").read_bytes()
    assert Queue(Settings().database_url).healthy()
