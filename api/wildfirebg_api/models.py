# SPDX-License-Identifier: GPL-3.0-or-later
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .run_time import ENGINE_MAX_STEPS, MAX_HORIZON_MIN, MAX_HORIZONS


class ErrorCode(StrEnum):
    invalid_request = "invalid_request"
    ignition_outside_landscape = "ignition_outside_landscape"
    ignition_not_burnable = "ignition_not_burnable"
    limit_exceeded = "limit_exceeded"
    landscape_not_found = "landscape_not_found"
    run_not_found = "run_not_found"
    run_not_ready = "run_not_ready"
    rate_limited = "rate_limited"
    engine_error = "engine_error"
    service_unavailable = "service_unavailable"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class ApiError(BaseModel):
    code: ErrorCode
    message: str
    details: dict = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    error: ApiError


class DomainError(Exception):
    def __init__(
        self,
        code: ErrorCode,
        status: int,
        message: str = "Request failed",
        retry_after: int | None = None,
    ) -> None:
        self.error = ApiError(code=code, message=message)
        self.status = status
        # Seconds for the Retry-After header. A 429 without a value keeps the documented 3600.
        self.retry_after = retry_after


class Ignition(StrictModel):
    lat: Annotated[float, Field(ge=-90, le=90)]
    lon: Annotated[float, Field(ge=-180, le=180)]


class Wind(StrictModel):
    speed_ms: Annotated[float, Field(ge=0, le=30)]
    toward_deg: Annotated[float, Field(ge=0, le=360)]


class RunRequest(StrictModel):
    landscape_id: str
    ignition: Ignition
    wind: Wind
    ensemble_size: Annotated[int, Field(strict=True, ge=1, le=2000)]
    # Exactly one of max_steps and horizon_min (ADR-0029 item 10). The step cap depends on the
    # landscape's step, so the service checks it; the schema keeps the engine's maximum.
    max_steps: Annotated[int, Field(strict=True, ge=1, le=ENGINE_MAX_STEPS)] | None = None
    horizon_min: Annotated[int, Field(strict=True, ge=1, le=MAX_HORIZON_MIN)] | None = None
    horizons_min: (
        Annotated[
            list[Annotated[int, Field(strict=True, ge=1)]],
            Field(min_length=1, max_length=MAX_HORIZONS),
        ]
        | None
    ) = None
    seed: Annotated[int, Field(strict=True, ge=0, lt=2**64)] | None = None

    @model_validator(mode="after")
    def _one_length(self) -> "RunRequest":
        if (self.max_steps is None) == (self.horizon_min is None):
            raise ValueError("Send exactly one of max_steps and horizon_min")
        horizons = self.horizons_min or []
        if any(later <= earlier for earlier, later in zip(horizons, horizons[1:])):
            raise ValueError("horizons_min must be strictly increasing")
        return self


RunState = Literal["queued", "running", "succeeded", "failed", "expired"]


class Links(BaseModel):
    self: str


class Submission(BaseModel):
    id: str
    state: RunState
    seed: int
    links: Links


class RunMetadata(BaseModel):
    id: str
    state: RunState
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    request: RunRequest
    error: ApiError | None
    seed: int
    device: str | None = None
    worker: str | None = None
    queue_position: int | None = Field(default=None, ge=1)
    queue_wait_ms: float | None = Field(default=None, ge=0)
    run_duration_ms: float | None = Field(default=None, ge=0)
    total_duration_ms: float | None = Field(default=None, ge=0)
    # Only for a succeeded run, from its stored manifest (ADR-0029 items 10 and 11).
    time_step_s: float | None = Field(default=None, gt=0)
    time_basis: str | None = None
    outside_calibrated_domain: bool | None = None


class PublicWorker(BaseModel):
    name: str
    device: str | None
    state: Literal["online", "busy", "offline"]
    last_seen_at: datetime
    heartbeat_age_s: float = Field(ge=0)
    offline_since: datetime | None
    completed_runs: int = Field(ge=0)
    median_run_ms: float | None = Field(ge=0)


class WorkersResponse(BaseModel):
    items: list[PublicWorker]


class DeviceStats(BaseModel):
    device: str | None
    computed_runs: int = Field(ge=0)
    members_simulated: int = Field(ge=0)
    share: float = Field(ge=0, le=1)


class ClusterStats(BaseModel):
    computed_runs: int = Field(ge=0)
    members_simulated: int = Field(ge=0)
    queue_length: int = Field(ge=0)
    devices: list[DeviceStats]


class Bounds(StrictModel):
    south: Annotated[float, Field(ge=-90, le=90)]
    west: Annotated[float, Field(ge=-180, le=180)]
    north: Annotated[float, Field(ge=-90, le=90)]
    east: Annotated[float, Field(ge=-180, le=180)]


class LandscapeInfo(BaseModel):
    id: str
    name: str
    rows: Annotated[int, Field(gt=0)]
    cols: Annotated[int, Field(gt=0)]
    cell_size_m: Annotated[float, Field(gt=0, allow_inf_nan=False)]
    # North-west corner of the top-left cell, the same point as the run result's
    # grid.origin (ADR-0014).
    origin: Ignition
    bounds: Bounds = Field(json_schema_extra={"readOnly": True})
    # Seconds per step of a run on this landscape under the API's model (ADR-0029 item 10).
    time_step_s: float | None = Field(default=None, gt=0)


class LandscapesResponse(BaseModel):
    items: list[LandscapeInfo]


class Grid(BaseModel):
    rows: int
    cols: int
    cell_size_m: float
    origin: Ignition
    bounds: Bounds = Field(json_schema_extra={"readOnly": True})


# The optional third output of a run (ADR-0021, ADR-0024). The name is fixed, never user input.
ARRIVAL_TIME_FILE = "arrival_time_mean.tif"


class HorizonFile(BaseModel):
    """One requested horizon's burn probability file (ADR-0029 item 9)."""

    minutes: int
    file: str
    url: str


class RunResult(BaseModel):
    id: str
    grid: Grid
    burn_probability_url: str
    manifest_url: str
    # Optional (ADR-0024): present only when the run stored an arrival-time raster.
    arrival_time_url: str | None = None
    # ADR-0029 items 10 and 11: from the stored manifest, absent when it gives no valid step.
    time_step_s: float | None = Field(default=None, gt=0)
    time_basis: str | None = None
    outside_calibrated_domain: bool | None = None
    # Every horizon the request asked for, in its order; empty without horizons.
    horizons: list[HorizonFile] = Field(default_factory=list)


class Health(BaseModel):
    status: Literal["ok"] = "ok"
    engine_version: str = "0.1.0"
    database: Literal["ok"] = "ok"
    engine_device: Literal["cpu", "cuda", "auto"] | None = None
