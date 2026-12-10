# SPDX-License-Identifier: GPL-3.0-or-later
import math
import os
import socket
from dataclasses import dataclass, field
from ipaddress import ip_network
from pathlib import Path

from .cluster import PUBLIC_NAME


@dataclass
class Settings:
    engine_device: str = field(default_factory=lambda: os.getenv("WILDFIRE_ENGINE_DEVICE", "cpu"))
    engine_timeout_s: float = field(
        default_factory=lambda: float(os.getenv("WILDFIRE_ENGINE_TIMEOUT_S", "120"))
    )
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "WILDFIRE_DATABASE_URL", "postgresql://wildfire:change-me@localhost:5432/wildfire"
        )
    )
    environment: str = field(default_factory=lambda: os.getenv("WILDFIRE_ENV", "production"))
    landscapes_dir: Path = field(
        default_factory=lambda: Path(os.getenv("WILDFIRE_LANDSCAPES_DIR", "./data/landscapes"))
    )
    # Optional further roots, separated by os.pathsep (";" on Windows, ":" elsewhere).
    # The first root that has a landscape id wins.
    extra_landscapes_dirs: list[Path] = field(
        default_factory=lambda: [
            Path(item)
            for item in os.getenv("WILDFIRE_EXTRA_LANDSCAPES_DIRS", "").split(os.pathsep)
            if item.strip()
        ]
    )
    # Worker scratch space for engine attempts. The API does not read it (ADR-0019).
    runs_dir: Path = field(default_factory=lambda: Path(os.getenv("WILDFIRE_RUNS_DIR", "./runs")))
    # Largest single output file a worker may store, in bytes.
    max_output_bytes: int = field(
        default_factory=lambda: int(os.getenv("WILDFIRE_MAX_OUTPUT_BYTES", "16777216"))
    )
    # Hours after which a succeeded run becomes expired and its outputs are deleted.
    output_retention_hours: float = field(
        default_factory=lambda: float(os.getenv("WILDFIRE_OUTPUT_RETENTION_HOURS", "168"))
    )
    # Keep the attempt directory of each run on the worker disk, for debugging.
    keep_run_files: bool = field(
        default_factory=lambda: os.getenv("WILDFIRE_KEEP_RUN_FILES", "") == "1"
    )
    # Queue rules for workers on several machines (ADR-0019).
    # A claim lasts this long; the worker renews it every third of this while the engine runs.
    lease_seconds: float = field(
        default_factory=lambda: float(os.getenv("WILDFIRE_LEASE_SECONDS", "45"))
    )
    # Claims after which an abandoned run fails instead of going back to the queue.
    max_attempts: int = field(default_factory=lambda: int(os.getenv("WILDFIRE_MAX_ATTEMPTS", "3")))
    # Names this worker in runs.worker and in the log. Never in an API response.
    worker_name: str = field(
        default_factory=lambda: os.getenv("WILDFIRE_WORKER_NAME", "") or socket.gethostname()
    )
    worker_public_name: str = field(
        default_factory=lambda: os.getenv("WILDFIRE_WORKER_PUBLIC_NAME", "")
    )
    # A worker claims only runs queued at least this long. A CPU worker waits a few seconds so
    # that a GPU worker, with 0, is first.
    worker_claim_delay_s: float = field(
        default_factory=lambda: float(os.getenv("WILDFIRE_WORKER_CLAIM_DELAY_S", "0"))
    )
    # API only: a run still queued after this long fails with service_unavailable when the API
    # next looks at it (a new submission, or a status request for it).
    queued_deadline_s: float = field(
        default_factory=lambda: float(os.getenv("WILDFIRE_QUEUED_DEADLINE_S", "1800"))
    )
    # Refuse a new run (503) unless a worker of the same model version reported in the last 45 s
    # (ADR-0029). Turn off only where no worker runs, as in tests.
    require_capable_worker: bool = field(
        default_factory=lambda: (
            os.getenv("WILDFIRE_REQUIRE_CAPABLE_WORKER", "true").strip().lower()
            in ("1", "true", "yes")
        )
    )
    # How often a worker re-reads which landscapes it can serve.
    landscape_refresh_s: float = field(
        default_factory=lambda: float(os.getenv("WILDFIRE_LANDSCAPE_REFRESH_S", "600"))
    )
    engine_config: Path = field(
        default_factory=lambda: Path(
            os.getenv("WILDFIRE_ENGINE_CONFIG", "./config/spread_model.yaml")
        )
    )
    engine_bin: Path = field(
        default_factory=lambda: Path(os.getenv("WILDFIRE_ENGINE_BIN", "./sim/build/wildfire-sim"))
    )
    max_ensemble: int = field(
        default_factory=lambda: min(2000, int(os.getenv("WILDFIRE_MAX_ENSEMBLE", "2000")))
    )
    max_grid_cells: int = field(
        default_factory=lambda: int(os.getenv("WILDFIRE_MAX_GRID_CELLS", "512"))
    )
    rate_limit_per_hour: int = field(
        default_factory=lambda: int(os.getenv("WILDFIRE_RATE_LIMIT_PER_HOUR", "30"))
    )
    max_request_body_bytes: int = field(
        default_factory=lambda: int(os.getenv("WILDFIRE_MAX_REQUEST_BODY_BYTES", "65536"))
    )
    # Requests of any kind per client a minute, on average (bursts up to a sixth of it); 0 off.
    request_limit_per_minute: int = field(
        default_factory=lambda: int(os.getenv("WILDFIRE_REQUEST_LIMIT_PER_MINUTE", "1800"))
    )
    # A new run is refused with 503 while this many runs are already queued, from all clients.
    max_queued_runs: int = field(
        default_factory=lambda: int(os.getenv("WILDFIRE_MAX_QUEUED_RUNS", "100"))
    )
    # Hours after which a finished run's client address is replaced (data minimisation).
    # At least one hour, the window of the submission limit.
    client_address_retention_hours: float = field(
        default_factory=lambda: float(os.getenv("WILDFIRE_CLIENT_ADDRESS_RETENTION_HOURS", "24"))
    )
    trusted_proxies: list[str] = field(
        default_factory=lambda: [
            item.strip()
            for item in os.getenv("WILDFIRE_TRUSTED_PROXIES", "").split(",")
            if item.strip()
        ]
    )
    cors_origins: list[str] = field(
        default_factory=lambda: os.getenv("WILDFIRE_CORS_ORIGINS", "http://localhost:5173").split(
            ","
        )
    )

    def __post_init__(self) -> None:
        if self.worker_public_name and not PUBLIC_NAME.fullmatch(self.worker_public_name):
            raise ValueError("WILDFIRE_WORKER_PUBLIC_NAME is invalid")
        if self.max_request_body_bytes < 1:
            raise ValueError("WILDFIRE_MAX_REQUEST_BODY_BYTES must be positive")
        if self.request_limit_per_minute < 0:
            raise ValueError("WILDFIRE_REQUEST_LIMIT_PER_MINUTE must be 0 or more")
        if self.max_queued_runs < 1:
            raise ValueError("WILDFIRE_MAX_QUEUED_RUNS must be at least 1")
        if not (
            math.isfinite(self.client_address_retention_hours)
            and self.client_address_retention_hours >= 1
        ):
            raise ValueError("WILDFIRE_CLIENT_ADDRESS_RETENTION_HOURS must be at least 1")
        if self.max_output_bytes < 1:
            raise ValueError("WILDFIRE_MAX_OUTPUT_BYTES must be positive")
        if self.output_retention_hours <= 0:
            raise ValueError("WILDFIRE_OUTPUT_RETENTION_HOURS must be positive")
        if not (math.isfinite(self.lease_seconds) and self.lease_seconds > 0):
            raise ValueError("WILDFIRE_LEASE_SECONDS must be a positive number")
        if self.max_attempts < 1:
            raise ValueError("WILDFIRE_MAX_ATTEMPTS must be at least 1")
        if not (math.isfinite(self.worker_claim_delay_s) and self.worker_claim_delay_s >= 0):
            raise ValueError("WILDFIRE_WORKER_CLAIM_DELAY_S must be a number, 0 or more")
        if not (math.isfinite(self.queued_deadline_s) and self.queued_deadline_s > 0):
            raise ValueError("WILDFIRE_QUEUED_DEADLINE_S must be a positive number")
        if not (math.isfinite(self.landscape_refresh_s) and self.landscape_refresh_s > 0):
            raise ValueError("WILDFIRE_LANDSCAPE_REFRESH_S must be a positive number")
        for proxy in self.trusted_proxies:
            ip_network(proxy)
        if self.engine_device not in ("cpu", "cuda", "auto"):
            raise ValueError("WILDFIRE_ENGINE_DEVICE must be cpu, cuda, or auto")
