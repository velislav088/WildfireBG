# SPDX-License-Identifier: GPL-3.0-or-later
import json
import secrets
import threading
import time
from datetime import datetime

from .cluster import CACHE_SECONDS
from .engine import Engine
from .landscapes import Landscapes
from .model_version import ModelConfig, read_model_config
from .models import (
    ARRIVAL_TIME_FILE,
    ClusterStats,
    DomainError,
    ErrorCode,
    Health,
    HorizonFile,
    LandscapeInfo,
    Links,
    RunMetadata,
    RunRequest,
    RunResult,
    Submission,
    WorkersResponse,
)
from .queue import QUEUE_FULL_RETRY_AFTER_S, Queue
from .run_time import (
    CPU_MAX_STEPS,
    TimeBasis,
    horizon_file,
    manifest_time,
    max_run_steps,
    steps_for_minutes,
    within_run,
)
from .settings import Settings


class Service:
    def __init__(self, settings: Settings, queue: Queue, engine: Engine) -> None:
        self.settings = settings
        self.queue = queue
        self.engine = engine
        self.landscapes = Landscapes(settings.landscapes_dir, settings.extra_landscapes_dirs)
        self._cluster_cache: dict[str, tuple[float, dict]] = {}
        self._cluster_lock = threading.Lock()
        self._model: ModelConfig | None = None
        self._model_lock = threading.Lock()

    @property
    def model(self) -> ModelConfig:
        """The model and its step, from one read of the engine config, kept until the process
        restarts (ADR-0029). A run is pinned to this model and converted with this step."""
        with self._model_lock:
            # Loaded once under the lock: a second load can never replace the first.
            if self._model is None:
                try:
                    self._model = read_model_config(self.settings.engine_config)
                except (OSError, ValueError) as exc:
                    raise DomainError(ErrorCode.service_unavailable, 503) from exc
            return self._model

    @property
    def model_version(self) -> str:
        """The model this API accepts runs for (ADR-0029)."""
        return self.model.model_version

    @property
    def time_basis(self) -> TimeBasis:
        """The step length of the same model."""
        return self.model.time_basis

    def time_step_s(self, cell_size_m: float) -> float:
        """Seconds per step on a landscape of this cell size, as the engine will compute it."""
        return self.time_basis.step_s(cell_size_m)

    def _cluster(self, kind: str) -> dict:
        with self._cluster_lock:
            now = time.monotonic()
            cached = self._cluster_cache.get(kind)
            if cached is not None and now - cached[0] < CACHE_SECONDS:
                return cached[1]
            value = getattr(self.queue.cluster, kind)()
            self._cluster_cache[kind] = (time.monotonic(), value)
            return value

    def workers(self) -> WorkersResponse:
        return WorkersResponse.model_validate(self._cluster("workers"))

    def stats(self) -> ClusterStats:
        return ClusterStats.model_validate(self._cluster("stats"))

    def health(self) -> Health:
        version = self.engine.version()
        if not self.queue.healthy() or not version:
            raise DomainError(ErrorCode.service_unavailable, 503, "Dependency unavailable")
        return Health(engine_version=version, engine_device=self.settings.engine_device)

    def submit(
        self, request: RunRequest, client: str, idempotency_key: str | None = None
    ) -> Submission:
        payload = request.model_dump(exclude_none=True)
        if idempotency_key is not None:
            if not (1 <= len(idempotency_key) <= 128) or any(
                not 33 <= ord(char) <= 126 for char in idempotency_key
            ):
                raise DomainError(ErrorCode.invalid_request, 422, "Invalid idempotency key")
            prior = self.queue.replay(payload, idempotency_key)
            if prior is not None:
                return self._submission(prior)
        if request.seed is not None and self.settings.environment != "development":
            raise DomainError(ErrorCode.invalid_request, 422, "Client seed requires development")
        if request.ensemble_size > self.settings.max_ensemble:
            raise DomainError(ErrorCode.limit_exceeded, 422)
        landscape = self.landscapes.get(request.landscape_id)
        if max(landscape.info.rows, landscape.info.cols) > self.settings.max_grid_cells:
            raise DomainError(ErrorCode.limit_exceeded, 422)
        # One snapshot of the model for the conversion, the cap and the pin (ADR-0029).
        model = self.model
        # Simulated time (ADR-0029 item 10): horizon_min becomes steps of this landscape's step.
        time_step_s = model.time_basis.step_s(landscape.info.cell_size_m)
        steps = (
            request.max_steps
            if request.horizon_min is None
            else steps_for_minutes(request.horizon_min, time_step_s)
        )
        if steps > max_run_steps(time_step_s):
            raise DomainError(ErrorCode.limit_exceeded, 422, "Run longer than the limit")
        horizons = request.horizons_min or []
        if not all(within_run(minutes, steps, time_step_s) for minutes in horizons):
            raise DomainError(ErrorCode.invalid_request, 422, "Horizon past the end of the run")
        cell = landscape.cell(request.ignition)
        # Fail runs nobody took, so a stuck run never counts against the queue cap for ever.
        self.queue.fail_stale_queued(self.settings.queued_deadline_s)
        # A run over CPU_MAX_STEPS steps also needs a live GPU worker (ADR-0029 item 13).
        if self.settings.require_capable_worker and not self.queue.capable_worker_seen(
            model.model_version, request.landscape_id, gpu=steps > CPU_MAX_STEPS
        ):
            raise DomainError(
                ErrorCode.service_unavailable,
                503,
                "No worker can take this run",
                retry_after=QUEUE_FULL_RETRY_AFTER_S,
            )
        seed = request.seed if request.seed is not None else secrets.randbits(64)
        # Request schema 2 only when the run needs it, so other runs stay exactly as before.
        engine_request = {
            "schema_version": 2 if horizons or steps > CPU_MAX_STEPS else 1,
            "ignition": cell,
            "wind": request.wind.model_dump(),
            "ensemble": {"size": request.ensemble_size, "seed": seed},
            "max_steps": steps,
        }
        if horizons:
            engine_request["horizons_min"] = list(horizons)
        row = self.queue.submit(
            payload,
            engine_request,
            seed,
            client,
            self.settings.rate_limit_per_hour,
            idempotency_key,
            max_queued=self.settings.max_queued_runs,
            model_version=model.model_version,
        )
        return self._submission(row)

    @staticmethod
    def _submission(row: dict) -> Submission:
        return Submission(
            id=row["id"],
            state=row["state"],
            seed=row["seed"],
            links=Links(self=f"/v1/runs/{row['id']}"),
        )

    def metadata(self, run_id: str) -> RunMetadata:
        run = self.queue.get(run_id)
        # A client polling a run that no worker takes sees it fail at the deadline, even when
        # nobody submits anything else. Re-read in any case: a concurrent poll may have failed it.
        if run["state"] == "queued":
            self.queue.fail_stale_queued(self.settings.queued_deadline_s)
            run = self.queue.get(run_id)
        # Never pass the internal runs.worker through the public model.
        run["worker"] = run["public_worker"]
        if run["state"] != "queued":
            run.pop("queue_position", None)
        created, started, finished = (
            run[key] for key in ("created_at", "started_at", "finished_at")
        )
        terminal = run["state"] in ("succeeded", "failed", "expired")

        def elapsed(first: datetime | None, last: datetime | None) -> float | None:
            return max(0.0, (last - first).total_seconds() * 1000) if first and last else None

        run["total_duration_ms"] = elapsed(created, finished)
        run["queue_wait_ms"] = elapsed(created, started or (finished if terminal else None))
        run["run_duration_ms"] = (
            0.0 if terminal and not started and finished else elapsed(started, finished)
        )
        if run["state"] == "succeeded":
            # Optional for legacy manifests; only the stored manifest may contribute.
            manifest = self._manifest(run_id)
            device = manifest.get("device") if isinstance(manifest, dict) else None
            if isinstance(device, str) and (
                device == "cpu" or (device.startswith("cuda:") and len(device) > 5)
            ):
                run["device"] = device
            run.update(manifest_time(manifest))
        return RunMetadata.model_validate(run)

    def _manifest(self, run_id: str) -> object:
        """The stored manifest, parsed, or None when it is missing or not JSON."""
        try:
            return json.loads(self.queue.output(run_id, "run_manifest.json") or b"")
        except ValueError:
            return None

    def landscape_infos(self) -> list[LandscapeInfo]:
        """The listing, with each landscape's step under the API's model (ADR-0029 item 10)."""
        return [
            item.info.model_copy(update={"time_step_s": self.time_step_s(item.info.cell_size_m)})
            for item in self.landscapes.all()
        ]

    def ready(self, run_id: str) -> dict:
        run = self.queue.get(run_id)
        if run["state"] != "succeeded":
            raise DomainError(ErrorCode.run_not_ready, 409)
        return run

    def result(self, run_id: str) -> RunResult:
        run = self.ready(run_id)
        fields = {}
        # Set only when the file exists, so that the route leaves it out otherwise (ADR-0024).
        if self.queue.has_output(run_id, ARRIVAL_TIME_FILE):
            fields["arrival_time_url"] = f"/v1/runs/{run_id}/arrival_time.tif"
        fields |= manifest_time(self._manifest(run_id))
        fields["horizons"] = [
            HorizonFile(
                minutes=minutes,
                file=horizon_file(minutes),
                url=f"/v1/runs/{run_id}/outputs/{horizon_file(minutes)}",
            )
            for minutes in run["request"].get("horizons_min", [])
        ]
        return RunResult(
            id=run_id,
            grid=self.landscapes.get(run["request"]["landscape_id"]).grid(),
            burn_probability_url=f"/v1/runs/{run_id}/burn_probability.tif",
            manifest_url=f"/v1/runs/{run_id}/manifest",
            **fields,
        )

    def optional_file(self, run_id: str, filename: str) -> bytes:
        """Return an optional stored output: ``run_not_found`` when the run has none (ADR-0024)."""
        run = self.ready(run_id)
        content = self.queue.output(run["id"], filename)
        if content is None:
            raise DomainError(ErrorCode.run_not_found, 404)
        return content

    def horizon(self, run_id: str, minutes: str) -> bytes:
        """Return one horizon file of a succeeded run (ADR-0029 item 9).

        ``run_not_found`` for minutes the request did not ask for, including any spelling other
        than the engine's (``015``); ``service_unavailable`` if a requested file is not stored.
        """
        run = self.ready(run_id)
        # Compared as text with the requested minutes, so no client string is ever parsed.
        asked = {str(value): value for value in run["request"].get("horizons_min", [])}
        if minutes not in asked:
            raise DomainError(ErrorCode.run_not_found, 404)
        return self.file(run_id, horizon_file(asked[minutes]))

    def file(self, run_id: str, filename: str) -> bytes:
        """Return a stored output of a succeeded run, looked up by run id and a fixed name."""
        run = self.ready(run_id)
        content = self.queue.output(run["id"], filename)
        if content is None:
            raise DomainError(ErrorCode.service_unavailable, 503, "Output unavailable")
        return content
