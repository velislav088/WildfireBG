# SPDX-License-Identifier: GPL-3.0-or-later
import json
import secrets

from .engine import Engine
from .landscapes import Landscapes
from .models import (
    ARRIVAL_TIME_FILE,
    DomainError,
    ErrorCode,
    Health,
    Links,
    RunMetadata,
    RunRequest,
    RunResult,
    Submission,
)
from .queue import Queue
from .settings import Settings


class Service:
    def __init__(self, settings: Settings, queue: Queue, engine: Engine) -> None:
        self.settings = settings
        self.queue = queue
        self.engine = engine
        self.landscapes = Landscapes(settings.landscapes_dir, settings.extra_landscapes_dirs)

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
        cell = landscape.cell(request.ignition)
        seed = request.seed if request.seed is not None else secrets.randbits(64)
        engine_request = {
            "schema_version": 1,
            "ignition": cell,
            "wind": request.wind.model_dump(),
            "ensemble": {"size": request.ensemble_size, "seed": seed},
            "max_steps": request.max_steps,
        }
        row = self.queue.submit(
            payload,
            engine_request,
            seed,
            client,
            self.settings.rate_limit_per_hour,
            idempotency_key,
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
        if run["state"] == "succeeded":
            # Optional for legacy manifests; only the stored manifest may contribute.
            try:
                manifest = json.loads(self.queue.output(run_id, "run_manifest.json") or b"")
                device = manifest.get("device")
                if isinstance(device, str) and (
                    device == "cpu" or (device.startswith("cuda:") and len(device) > 5)
                ):
                    run["device"] = device
            except (ValueError, AttributeError):
                pass
        return RunMetadata.model_validate(run)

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

    def file(self, run_id: str, filename: str) -> bytes:
        """Return a stored output of a succeeded run, looked up by run id and a fixed name."""
        run = self.ready(run_id)
        content = self.queue.output(run["id"], filename)
        if content is None:
            raise DomainError(ErrorCode.service_unavailable, 503, "Output unavailable")
        return content
