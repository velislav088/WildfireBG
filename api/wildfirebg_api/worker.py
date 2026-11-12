# SPDX-License-Identifier: GPL-3.0-or-later
import json
import logging
import math
import shutil
import sys
import time
from pathlib import Path

from .engine import Engine, SubprocessEngine
from .landscapes import Landscapes
from .models import ARRIVAL_TIME_FILE, ApiError, ErrorCode
from .queue import Queue
from .settings import Settings

logger = logging.getLogger(__name__)

# The only files a worker stores (ADR-0019). Never a directory listing.
OUTPUT_NAMES = ("burn_probability.tif", "run_manifest.json")
# Stored when the engine wrote it. An engine without it (older than ADR-0021) still succeeds.
OPTIONAL_OUTPUT_NAMES = (ARRIVAL_TIME_FILE,)
# Housekeeping that removes expired outputs runs at most this often per worker.
RETENTION_SWEEP_INTERVAL_S = 600.0


class Worker:
    def __init__(
        self, queue: Queue, engine: Engine, landscapes: Landscapes, settings: Settings
    ) -> None:
        self.queue = queue
        self.engine = engine
        self.landscapes = landscapes
        self.settings = settings
        self._last_retention_sweep: float | None = None

    def sweep_retention(self) -> None:
        """Expire old succeeded runs and delete their outputs, at most every ten minutes."""
        now = time.monotonic()
        if (
            self._last_retention_sweep is not None
            and now - self._last_retention_sweep < RETENTION_SWEEP_INTERVAL_S
        ):
            return
        self._last_retention_sweep = now
        self.queue.expire_outputs(self.settings.output_retention_hours)

    def read_outputs(self, out: Path) -> tuple[dict[str, bytes] | None, ApiError | None]:
        """Read the allowlisted engine outputs, or say why the run must fail."""
        outputs = {}
        for name in (*OUTPUT_NAMES, *OPTIONAL_OUTPUT_NAMES):
            path = out / name
            if not path.is_file():
                if name in OPTIONAL_OUTPUT_NAMES:
                    continue
                return None, ApiError(code=ErrorCode.engine_error, message="Engine output missing")
            if path.stat().st_size > self.settings.max_output_bytes:
                return None, ApiError(
                    code=ErrorCode.engine_error, message="Engine output too large"
                )
            outputs[name] = path.read_bytes()
        return outputs, None

    def once(self) -> bool:
        self.queue.requeue_expired()
        self.sweep_retention()
        run = self.queue.claim(
            lease_seconds=max(300, math.ceil(self.settings.engine_timeout_s) + 30)
        )
        if run is None:
            return False
        error = None
        outputs = None
        out = self.settings.runs_dir / run["id"] / run["lease_token"]
        try:
            landscape = self.landscapes.get(run["request"]["landscape_id"])
            out.mkdir(parents=True)
            result = self.engine.run(run["engine_request"], landscape.directory, out)
            if result.exit_code:
                code = {4: ErrorCode.limit_exceeded}.get(result.exit_code, ErrorCode.engine_error)
                error = ApiError(code=code, message="Engine run failed")
            else:
                outputs, error = self.read_outputs(out)
        except Exception:
            # Never include request bodies, seeds, command lines or credentials in logs.
            error = ApiError(code=ErrorCode.engine_error, message="Engine run failed")
            outputs = None
        # Outputs and the state change are one transaction; a lost lease stores nothing.
        accepted = self.queue.finish(run, error, outputs)
        if not self.settings.keep_run_files:
            # The outcome is recorded. The engine log and request stay beside the directory.
            shutil.rmtree(out, ignore_errors=True)
        logger.info(
            json.dumps(
                {
                    "event": "run_finished",
                    "id": run["id"],
                    "accepted": accepted,
                    "code": error.code if error else None,
                }
            )
        )
        return True


def main() -> None:
    logging.basicConfig(stream=sys.stdout, level=logging.INFO, format="%(message)s")
    settings = Settings()
    worker = Worker(
        Queue(settings.database_url),
        SubprocessEngine(
            settings.engine_bin,
            settings.engine_config,
            settings.engine_timeout_s,
            device=settings.engine_device,
        ),
        Landscapes(settings.landscapes_dir, settings.extra_landscapes_dirs),
        settings,
    )
    while True:
        if not worker.once():
            time.sleep(1)


if __name__ == "__main__":
    main()
