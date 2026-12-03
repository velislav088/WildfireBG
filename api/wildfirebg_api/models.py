# SPDX-License-Identifier: GPL-3.0-or-later
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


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
    max_steps: Annotated[int, Field(strict=True, ge=1, le=1000)]
    seed: Annotated[int, Field(strict=True, ge=0, lt=2**64)] | None = None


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


class RunResult(BaseModel):
    id: str
    grid: Grid
    burn_probability_url: str
    manifest_url: str
    # Optional (ADR-0024): present only when the run stored an arrival-time raster.
    arrival_time_url: str | None = None


class Health(BaseModel):
    status: Literal["ok"] = "ok"
    engine_version: str = "0.1.0"
    database: Literal["ok"] = "ok"
    engine_device: Literal["cpu", "cuda", "auto"] | None = None
