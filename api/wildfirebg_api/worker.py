# SPDX-License-Identifier: GPL-3.0-or-later
import json
import logging
import shutil
import sys
import threading
import time
from pathlib import Path
from uuid import uuid4

from .cluster import HEARTBEAT_INTERVAL_S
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


class Heartbeat:
    """Renews a run's lease from a background thread while the engine runs (ADR-0019).

    The engine call blocks, so the lease cannot be renewed from the worker loop. Each renewal is
    its own short database call. A failed renewal is logged and retried at the next beat; the
    engine is never killed because of it. If the lease is really lost, ``finish`` refuses the
    result and the run goes back to the queue.
    """

    def __init__(self, queue: Queue, run: dict, lease_seconds: float) -> None:
        self.queue = queue
        self.run = run
        self.lease_seconds = lease_seconds
        self.interval = lease_seconds / 3
        self.lost = False
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._beat, name="heartbeat", daemon=True)

    def __enter__(self) -> "Heartbeat":
        self._thread.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self._stop.set()
        self._thread.join()

    def _beat(self) -> None:
        while not self._stop.wait(self.interval):
            try:
                if not self.queue.renew(self.run, self.lease_seconds):
                    self.lost = True
                    logger.warning(json.dumps({"event": "lease_lost", "id": self.run["id"]}))
                    return
            except Exception:
                # Network or database trouble: keep trying, keep the engine running.
                logger.warning(json.dumps({"event": "lease_renew_failed", "id": self.run["id"]}))


class RegistryHeartbeat:
    """Public presence only: independent of the run lease and active while idle."""

    def __init__(self, worker: "Worker") -> None:
        self.worker = worker
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._beat, name="public-heartbeat", daemon=True)

    def __enter__(self) -> "RegistryHeartbeat":
        self.worker.announce()
        self._thread.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self._stop.set()
        self._thread.join()

    def _beat(self) -> None:
        while not self._stop.wait(HEARTBEAT_INTERVAL_S):
            self.worker.announce()


class Worker:
    def __init__(
        self, queue: Queue, engine: Engine, landscapes: Landscapes, settings: Settings
    ) -> None:
        self.queue = queue
        self.engine = engine
        self.landscapes = landscapes
        self.settings = settings
        self.instance_id = uuid4().hex
        self._last_retention_sweep: float | None = None
        self._servable: list[str] = []
        self._servable_at: float | None = None
        self.announce()

    def announce(self) -> None:
        if not self.settings.worker_public_name:
            return
        try:
            if not self.queue.cluster.announce(self.settings.worker_public_name, self.instance_id):
                logger.error(json.dumps({"event": "public_worker_name_conflict"}))
        except Exception:
            # Presence failure never renews a lease or prevents computation.
            logger.warning(json.dumps({"event": "public_worker_heartbeat_failed"}))

    def sweep_retention(self) -> None:
        """Expire old succeeded runs and delete their outputs, at most every ten minutes.

        The same sweep forgets the client address of finished runs past its retention.
        """
        now = time.monotonic()
        if (
            self._last_retention_sweep is not None
            and now - self._last_retention_sweep < RETENTION_SWEEP_INTERVAL_S
        ):
            return
        self._last_retention_sweep = now
        self.queue.expire_outputs(self.settings.output_retention_hours)
        try:
            self.queue.forget_client_addresses(self.settings.client_address_retention_hours)
        except Exception:
            # Housekeeping never stops computation; the next sweep tries again.
            logger.warning(json.dumps({"event": "client_address_sweep_failed"}))

    def servable_landscapes(self) -> list[str]:
        """Landscapes this worker can serve, re-read every ``landscape_refresh_s`` seconds."""
        now = time.monotonic()
        if (
            self._servable_at is None
            or now - self._servable_at >= self.settings.landscape_refresh_s
        ):
            self._servable_at = now
            self._servable = self.landscapes.servable()
            if not self._servable:
                logger.warning(json.dumps({"event": "no_servable_landscape"}))
        return self._servable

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
        self.queue.requeue_expired(self.settings.max_attempts)
        self.sweep_retention()
        run = self.queue.claim(
            lease_seconds=self.settings.lease_seconds,
            worker=self.settings.worker_name,
            claim_delay_s=self.settings.worker_claim_delay_s,
            landscapes=self.servable_landscapes(),
            instance_id=self.instance_id,
        )
        if run is None:
            return False
        error = None
        outputs = None
        out = self.settings.runs_dir / run["id"] / run["lease_token"]
        with Heartbeat(self.queue, run, self.settings.lease_seconds):
            try:
                landscape = self.landscapes.get(run["request"]["landscape_id"])
                out.mkdir(parents=True)
                result = self.engine.run(run["engine_request"], landscape.directory, out)
                if result.exit_code:
                    code = {4: ErrorCode.limit_exceeded}.get(
                        result.exit_code, ErrorCode.engine_error
                    )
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
                    "worker": self.settings.worker_name,
                    "attempt": run["attempts"],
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
    with RegistryHeartbeat(worker):
        while True:
            if not worker.once():
                time.sleep(1)


if __name__ == "__main__":
    main()
