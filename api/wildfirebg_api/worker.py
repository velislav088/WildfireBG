# SPDX-License-Identifier: GPL-3.0-or-later
import json
import logging
import shutil
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

from .cluster import HEARTBEAT_INTERVAL_S
from .engine import Engine, SubprocessEngine
from .landscapes import Landscapes
from .model_version import read_model_version, snapshot_engine_config
from .models import ARRIVAL_TIME_FILE, ApiError, ErrorCode
from .queue import GPU_DEVICES, Queue
from .run_time import horizon_file, max_run_steps, read_time_basis
from .settings import Settings

logger = logging.getLogger(__name__)

# The only files a worker stores (ADR-0019). Never a directory listing.
OUTPUT_NAMES = ("burn_probability.tif", "run_manifest.json")
# Stored when the engine wrote it. An engine without it (older than ADR-0021) still succeeds.
OPTIONAL_OUTPUT_NAMES = (ARRIVAL_TIME_FILE,)
# Housekeeping that removes expired outputs runs at most this often per worker.
RETENTION_SWEEP_INTERVAL_S = 600.0
# After a database or network failure the worker loop waits 1 s, then doubles up to 15 s.
BACKOFF_FIRST_S = 1.0
BACKOFF_MAX_S = 15.0


def backoff_delay(failures: int) -> float:
    """Wait before retry number ``failures`` (1 for the first): 1, 2, 4, 8, 15, 15 ... seconds."""
    return min(BACKOFF_MAX_S, BACKOFF_FIRST_S * 2 ** min(max(0, failures - 1), 10))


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
        # Monotonic time of the last confirmed lease (the claim, then each renewal).
        self.confirmed_at = time.monotonic()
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
                self.confirmed_at = time.monotonic()
            except Exception:
                # Network or database trouble: keep trying, keep the engine running.
                logger.warning(json.dumps({"event": "lease_renew_failed", "id": self.run["id"]}))
                if not self.lost and time.monotonic() - self.confirmed_at >= self.lease_seconds:
                    # The lease has run out on the database side too: finish will be refused.
                    self.lost = True
                    logger.warning(json.dumps({"event": "lease_lost", "id": self.run["id"]}))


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
        self,
        queue: Queue,
        engine: Engine,
        landscapes: Landscapes,
        settings: Settings,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.sleep = sleep
        self.queue = queue
        self.engine = engine
        self.landscapes = landscapes
        self.settings = settings
        self.instance_id = uuid4().hex
        # Fails at start, before any claim, when the config names no model (ADR-0029).
        self.model_version = read_model_version(settings.engine_config)
        # The step length of the same config: it sets each run's step cap (ADR-0029 item 13).
        self.time_basis = read_time_basis(settings.engine_config)
        self._last_retention_sweep: float | None = None
        self._servable: list[str] = []
        self._servable_at: float | None = None
        # Only the claim path refreshes the list; the heartbeat reports the last one it found.
        self.servable_landscapes()
        self.announce()

    def announce(self) -> None:
        try:
            self.queue.report_model(
                self.instance_id,
                self.model_version,
                list(self._servable),
                device=self.settings.engine_device,
            )
        except Exception:
            logger.warning(json.dumps({"event": "worker_model_report_failed"}))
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

    def read_outputs(
        self, out: Path, horizons: list[int] | None = None
    ) -> tuple[dict[str, bytes] | None, ApiError | None]:
        """Read the allowlisted engine outputs, or say why the run must fail.

        ``horizons``: the minutes the request asked for. Their files are read as the manifest's
        ``horizons`` names them, and each one is required (ADR-0029 item 9).
        """
        missing = ApiError(code=ErrorCode.engine_error, message="Engine output missing")
        outputs = {}
        for name in (*OUTPUT_NAMES, *OPTIONAL_OUTPUT_NAMES):
            if not (out / name).is_file():
                if name in OPTIONAL_OUTPUT_NAMES:
                    continue
                return None, missing
            error = self._read(out, name, outputs)
            if error:
                return None, error
        if horizons:
            if not self.manifest_names_horizons(outputs["run_manifest.json"], horizons):
                return None, missing
            for minutes in horizons:
                if not (out / horizon_file(minutes)).is_file():
                    return None, missing
                error = self._read(out, horizon_file(minutes), outputs)
                if error:
                    return None, error
        return outputs, None

    def _read(self, out: Path, name: str, outputs: dict[str, bytes]) -> ApiError | None:
        path = out / name
        if path.stat().st_size > self.settings.max_output_bytes:
            return ApiError(code=ErrorCode.engine_error, message="Engine output too large")
        outputs[name] = path.read_bytes()
        return None

    @staticmethod
    def manifest_names_horizons(manifest: bytes, horizons: list[int]) -> bool:
        """True when the manifest's ``horizons`` names every requested horizon with the engine's
        file name. Other entries are ignored: a file name is never taken from the manifest."""
        try:
            listed = json.loads(manifest).get("horizons")
        except (ValueError, AttributeError):
            return False
        if not isinstance(listed, list):
            return False
        named = {
            entry["minutes"]
            for entry in listed
            if isinstance(entry, dict)
            and type(entry.get("minutes")) is int
            and entry.get("file") == horizon_file(entry["minutes"])
        }
        return set(horizons) <= named

    def finish_with_retry(
        self,
        run: dict,
        error: ApiError | None,
        outputs: dict[str, bytes] | None,
        confirmed_at: float,
    ) -> bool:
        """Record the outcome, retrying through a database outage while the lease can still hold.

        The lease lasts ``lease_seconds`` after its last confirmation. Past that the database
        refuses the result anyway, so the run is abandoned here and requeued by whichever worker
        reaches the queue next (ADR-0019). Returns the ``accepted`` answer of ``finish``.
        """
        deadline = confirmed_at + self.settings.lease_seconds
        failures = 0
        while True:
            try:
                return self.queue.finish(run, error, outputs)
            except Exception as exc:
                failures += 1
                logger.warning(
                    json.dumps(
                        {
                            "event": "run_finish_failed",
                            "id": run["id"],
                            "error": type(exc).__name__,
                            "failures": failures,
                        }
                    )
                )
                delay = backoff_delay(failures)
                if time.monotonic() + delay >= deadline:
                    logger.warning(json.dumps({"event": "run_abandoned_locally", "id": run["id"]}))
                    return False
                self.sleep(delay)

    def once(self) -> bool:
        self.queue.requeue_expired(self.settings.max_attempts)
        self.sweep_retention()
        run = self.queue.claim(
            lease_seconds=self.settings.lease_seconds,
            worker=self.settings.worker_name,
            claim_delay_s=self.settings.worker_claim_delay_s,
            landscapes=self.servable_landscapes(),
            instance_id=self.instance_id,
            model_version=self.model_version,
            gpu=self.settings.engine_device in GPU_DEVICES,
        )
        if run is None:
            return False
        error = None
        outputs = None
        out = self.settings.runs_dir / run["id"] / run["lease_token"]
        with Heartbeat(self.queue, run, self.settings.lease_seconds) as heartbeat:
            try:
                landscape = self.landscapes.get(run["request"]["landscape_id"])
                out.mkdir(parents=True)
                # The engine's operator cap equals the API's cap for this run's step (ADR-0029).
                cap = max_run_steps(self.time_basis.step_s(landscape.info.cell_size_m))
                result = self.engine.run(
                    run["engine_request"], landscape.directory, out, max_steps=cap
                )
                if result.exit_code:
                    code = {4: ErrorCode.limit_exceeded}.get(
                        result.exit_code, ErrorCode.engine_error
                    )
                    error = ApiError(code=code, message="Engine run failed")
                else:
                    outputs, error = self.read_outputs(
                        out, run["engine_request"].get("horizons_min")
                    )
            except Exception:
                # Never include request bodies, seeds, command lines or credentials in logs.
                error = ApiError(code=ErrorCode.engine_error, message="Engine run failed")
                outputs = None
        try:
            # Outputs and the state change are one transaction; a lost lease stores nothing.
            accepted = self.finish_with_retry(run, error, outputs, heartbeat.confirmed_at)
        finally:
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


def run_forever(
    worker: Worker,
    sleep: Callable[[float], None] = time.sleep,
    should_stop: Callable[[], bool] = lambda: False,
) -> None:
    """Claim and compute runs for ever. A failed iteration never ends the process.

    A database or network failure is logged as ``worker_loop_failed`` and retried with a capped
    exponential backoff; ``worker_loop_recovered`` is logged when an iteration works again.
    """
    failures = 0
    while not should_stop():
        try:
            busy = worker.once()
        except Exception as exc:
            # Only the exception class is logged: libpq messages can carry connection details.
            failures += 1
            logger.warning(
                json.dumps(
                    {
                        "event": "worker_loop_failed",
                        "error": type(exc).__name__,
                        "failures": failures,
                    }
                )
            )
            sleep(backoff_delay(failures))
            continue
        if failures:
            logger.warning(json.dumps({"event": "worker_loop_recovered", "failures": failures}))
            failures = 0
        if not busy:
            sleep(1)


def build_worker(settings: Settings) -> Worker:
    """The worker process: its declared model and its engine use one copy of the config."""
    settings = replace(
        settings, engine_config=snapshot_engine_config(settings.engine_config, settings.runs_dir)
    )
    return Worker(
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


def main() -> None:
    logging.basicConfig(stream=sys.stdout, level=logging.INFO, format="%(message)s")
    worker = build_worker(Settings())
    with RegistryHeartbeat(worker):
        run_forever(worker)


if __name__ == "__main__":
    main()
