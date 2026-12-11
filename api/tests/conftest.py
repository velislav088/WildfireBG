# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import json
import os
import shutil
import socket
import subprocess
from pathlib import Path
from typing import Any
from uuid import uuid4

import numpy as np
import psycopg
import pytest
import rasterio
from fastapi.testclient import TestClient
from rasterio.transform import from_origin

from wildfirebg_api.engine import EngineResult
from wildfirebg_api.main import create_app
from wildfirebg_api.queue import Queue
from wildfirebg_api.settings import Settings


def postgres_binary(name: str) -> Path | None:
    candidates = [
        Path(os.environ.get("PG_BIN", ".venv/postgres/pgsql/bin")),
        *Path("/usr/lib/postgresql").glob("*/bin"),
    ]
    executable = f"{name}.exe" if os.name == "nt" else name
    binary = next((p / executable for p in candidates if (p / executable).exists()), None)
    from_path = shutil.which(name)
    return binary or (Path(from_path) if from_path else None)


@pytest.fixture(scope="session")
def database_url(tmp_path_factory: Any) -> Any:
    supplied = os.environ.get("WILDFIRE_TEST_DATABASE_URL")
    if supplied:
        yield supplied
        return
    initdb = postgres_binary("initdb")
    if initdb is None:
        pytest.fail("Install PostgreSQL 16 or set WILDFIRE_TEST_DATABASE_URL / PG_BIN")
    binary = initdb.parent
    data = tmp_path_factory.mktemp("postgres") / "data"
    subprocess.run(
        [str(binary / "initdb"), "-D", str(data), "-A", "trust", "-U", "postgres"],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    ctl = str(binary / "pg_ctl")
    options = f"-h 127.0.0.1 -p {port}"
    if os.name != "nt":
        # Debian builds otherwise use /var/run/postgresql, unwritable by the CI user.
        options += f" -k {data.parent}"
    started = subprocess.run(
        [
            ctl,
            "-D",
            str(data),
            "-l",
            str(data.parent / "pg.log"),
            "-o",
            options,
            "-w",
            "start",
        ],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if started.returncode:
        pytest.fail((data.parent / "pg.log").read_text())
    try:
        yield f"postgresql://postgres@127.0.0.1:{port}/postgres"
    finally:
        subprocess.run(
            [ctl, "-D", str(data), "-m", "immediate", "-w", "stop"], check=True, capture_output=True
        )


@pytest.fixture
def queue(database_url: Any) -> Any:
    schema = "test_" + uuid4().hex
    with psycopg.connect(database_url, autocommit=True) as conn:
        conn.execute(f'CREATE SCHEMA "{schema}"')
    url = psycopg.conninfo.make_conninfo(database_url, options=f"-c search_path={schema}")
    result = Queue(url)
    result.migrate()
    try:
        yield result
    finally:
        with psycopg.connect(database_url, autocommit=True) as conn:
            conn.execute(f'DROP SCHEMA "{schema}" CASCADE')


class FakeEngine:
    """Only tests configure this adapter; production never selects it."""

    def __init__(self, exit_code: Any = 0, timeout: Any = False) -> None:
        self.exit_code = exit_code
        self.timeout = timeout
        self.available = True
        self.arrival = False  # also write arrival_time_mean.tif, as an engine with ADR-0021 does
        self.manifest_extra: dict = {}  # more manifest fields, such as ADR-0029's time fields
        self.requests = []
        self.max_steps = []  # the operator cap (--max-steps) of each run

    def healthy(self) -> Any:
        return self.available

    def version(self) -> str | None:
        return "0.1.0" if self.available else None

    def run(self, request: Any, landscape_dir: Any, out_dir: Any, max_steps: Any = None) -> Any:
        self.requests.append(request)
        self.max_steps.append(max_steps)
        if self.timeout:
            raise TimeoutError("fake timeout")
        if self.exit_code:
            return EngineResult(exit_code=self.exit_code)
        with rasterio.open(landscape_dir / "fuel.tif") as src:
            profile = src.profile | {"dtype": "float32", "nodata": None}
            values = np.full(src.shape, 0.5, dtype="float32")
            src_shape = src.shape
        with rasterio.open(out_dir / "burn_probability.tif", "w", **profile) as dst:
            dst.write(values, 1)
        if self.arrival:
            steps = np.full(src_shape, -1.0, dtype="float32")
            steps[1, 1] = 0.0  # the ignition cell
            steps[1, 2] = 3.5
            arrival_profile = profile | {"nodata": -1.0}  # as the engine writes it
            with rasterio.open(out_dir / "arrival_time_mean.tif", "w", **arrival_profile) as dst:
                dst.write(steps, 1)
        # One file per horizon and the manifest's horizons list, as the engine writes them.
        horizons = []
        for minutes in request.get("horizons_min", []):
            name = f"burn_probability_{minutes}min.tif"
            with rasterio.open(out_dir / name, "w", **profile) as dst:
                dst.write(np.full(src_shape, 0.25, dtype="float32"), 1)
            horizons.append({"minutes": minutes, "file": name})
        manifest = {"schema_version": 1, "engine_version": "0.1.0", "request": request}
        if horizons:
            manifest["horizons"] = horizons
        (out_dir / "run_manifest.json").write_text(json.dumps(manifest | self.manifest_extra))
        return EngineResult(exit_code=0)


def make_tile(
    directory: Path,
    name: str,
    crs: str,
    left: float,
    top: float,
    fuel: Any,
    cell_size_m: float = 30,
) -> None:
    """Write a small landscape (manifest, fuel and elevation) for tests."""
    directory.mkdir(parents=True)
    rows, cols = fuel.shape
    (directory / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "name": name,
                "crs": crs,
                "rows": rows,
                "cols": cols,
                "cell_size_m": cell_size_m,
            }
        )
    )
    profile = {
        "driver": "GTiff",
        "width": cols,
        "height": rows,
        "count": 1,
        "crs": crs,
        "transform": from_origin(left, top, cell_size_m, cell_size_m),
    }
    with rasterio.open(directory / "fuel.tif", "w", dtype="uint8", **profile) as dst:
        dst.write(fuel.astype("uint8"), 1)
    with rasterio.open(directory / "elevation.tif", "w", dtype="float32", **profile) as dst:
        dst.write(np.full(fuel.shape, 500, dtype="float32"), 1)
    # Workers claim only landscapes whose rasters match the pinned checksums (T-046).
    manifest = json.loads((directory / "manifest.json").read_text())
    manifest["checksums"] = {
        raster: hashlib.sha256((directory / raster).read_bytes()).hexdigest()
        for raster in ("elevation.tif", "fuel.tif")
    }
    (directory / "manifest.json").write_text(json.dumps(manifest))


@pytest.fixture
def setup(tmp_path: Any, queue: Any) -> Any:
    landscapes = tmp_path / "landscapes"
    fuel = np.ones((4, 4), dtype="uint8")
    fuel[0, 0] = 0
    make_tile(landscapes / "synthetic-01", "Synthetic hills", "EPSG:32635", 350000, 4740000, fuel)
    config = tmp_path / "model.yaml"
    config.write_text("schema_version: 1\nmodel_version: 0.1-provisional\ntime_step_s: 12\n")
    settings = Settings(
        database_url=queue.database_url,
        landscapes_dir=landscapes,
        runs_dir=tmp_path / "runs",
        engine_config=config,
        environment="development",
        require_capable_worker=False,
    )
    engine = FakeEngine()
    app = create_app(settings, queue=queue, engine=engine)
    with TestClient(app) as client:
        yield client, app.state.service, engine


@pytest.fixture
def payload(setup: Any) -> Any:
    from pyproj import Transformer

    lon, lat = Transformer.from_crs(32635, 4326, always_xy=True).transform(350045, 4739955)
    return {
        "landscape_id": "synthetic-01",
        "ignition": {"lat": lat, "lon": lon},
        "wind": {"speed_ms": 6.0, "toward_deg": 225.0},
        "ensemble_size": 10,
        "max_steps": 20,
    }
