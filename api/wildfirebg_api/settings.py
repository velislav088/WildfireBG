# SPDX-License-Identifier: GPL-3.0-or-later
import os
from dataclasses import dataclass, field
from ipaddress import ip_network
from pathlib import Path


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
        if self.max_request_body_bytes < 1:
            raise ValueError("WILDFIRE_MAX_REQUEST_BODY_BYTES must be positive")
        if self.max_output_bytes < 1:
            raise ValueError("WILDFIRE_MAX_OUTPUT_BYTES must be positive")
        if self.output_retention_hours <= 0:
            raise ValueError("WILDFIRE_OUTPUT_RETENTION_HOURS must be positive")
        for proxy in self.trusted_proxies:
            ip_network(proxy)
        if self.engine_device not in ("cpu", "cuda", "auto"):
            raise ValueError("WILDFIRE_ENGINE_DEVICE must be cpu, cuda, or auto")
