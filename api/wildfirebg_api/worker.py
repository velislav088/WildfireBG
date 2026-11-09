# SPDX-License-Identifier: GPL-3.0-or-later
import json
import logging
import math
import sys
import time

from .engine import Engine, SubprocessEngine
from .landscapes import Landscapes
from .models import ApiError, ErrorCode
from .queue import Queue
from .settings import Settings

logger = logging.getLogger(__name__)


class Worker:
    def __init__(
        self, queue: Queue, engine: Engine, landscapes: Landscapes, settings: Settings
    ) -> None:
        self.queue = queue
        self.engine = engine
        self.landscapes = landscapes
        self.settings = settings

    def once(self) -> bool:
        self.queue.requeue_expired()
        run = self.queue.claim(
            lease_seconds=max(300, math.ceil(self.settings.engine_timeout_s) + 30)
        )
        if run is None:
            return False
        error = None
        try:
            landscape = self.landscapes.get(run["request"]["landscape_id"])
            out = self.settings.runs_dir / run["id"] / run["lease_token"]
            out.mkdir(parents=True)
            result = self.engine.run(run["engine_request"], landscape.directory, out)
            if result.exit_code:
                code = {4: ErrorCode.limit_exceeded}.get(result.exit_code, ErrorCode.engine_error)
                error = ApiError(code=code, message="Engine run failed")
            elif not all(
                (out / name).is_file() for name in ("burn_probability.tif", "run_manifest.json")
            ):
                error = ApiError(code=ErrorCode.engine_error, message="Engine output missing")
        except Exception:
            # Never include request bodies, seeds, command lines or credentials in logs.
            error = ApiError(code=ErrorCode.engine_error, message="Engine run failed")
        accepted = self.queue.finish(run, error)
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
