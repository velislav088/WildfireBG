# SPDX-License-Identifier: GPL-3.0-or-later
import json
import logging
import math
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import rasterio
from pyproj import Transformer
from rasterio.crs import CRS

from .models import DomainError, ErrorCode, Grid, Ignition, LandscapeInfo

logger = logging.getLogger(__name__)

# A tile is listed only when both rasters exist. The Kresna manifest is committed but its
# rasters are built locally (scripts/data/make_bulgaria_landscape.py), so a checkout
# without the built tile must skip it rather than fail.
RASTERS = ("fuel.tif", "elevation.tif")


@dataclass
class Landscape:
    directory: Path
    info: LandscapeInfo
    crs: CRS

    def cell(self, ignition: Ignition) -> dict[str, int]:
        with rasterio.open(self.directory / "fuel.tif") as raster:
            x, y = Transformer.from_crs(4326, self.crs, always_xy=True).transform(
                ignition.lon, ignition.lat
            )
            if not math.isfinite(x) or not math.isfinite(y):
                raise DomainError(ErrorCode.ignition_outside_landscape, 422)
            row, col = raster.index(x, y)
            if not (0 <= row < raster.height and 0 <= col < raster.width):
                raise DomainError(ErrorCode.ignition_outside_landscape, 422)
            fuel = raster.read(1, window=((row, row + 1), (col, col + 1)), masked=True)
            if fuel.mask.any() or int(fuel[0, 0]) == 0:
                raise DomainError(ErrorCode.ignition_not_burnable, 422)
            return {"row": row, "col": col}

    def grid(self) -> Grid:
        return Grid(
            rows=self.info.rows,
            cols=self.info.cols,
            cell_size_m=self.info.cell_size_m,
            origin=self.info.origin,
        )


class Landscapes:
    def __init__(self, root: Path, extra: Iterable[Path] = ()) -> None:
        self.roots = [root, *extra]

    def all(self) -> list[Landscape]:
        result = []
        seen: set[str] = set()
        for root in self.roots:
            for path in sorted(root.glob("*/manifest.json")):
                landscape_id = path.parent.name
                if landscape_id in seen:
                    continue
                if not all((path.parent / name).is_file() for name in RASTERS):
                    logger.info("Skipping landscape %s: rasters not built", path.parent)
                    continue
                result.append(self._load(path))
                seen.add(landscape_id)
        return result

    @staticmethod
    def _load(path: Path) -> Landscape:
        try:
            data = json.loads(path.read_text())
            crs = CRS.from_user_input(data["crs"])
            with rasterio.open(path.parent / "fuel.tif") as fuel:
                if (fuel.height, fuel.width) != (data["rows"], data["cols"]) or fuel.crs != crs:
                    raise ValueError("Manifest and fuel grid differ")
                # North-west corner of the top-left cell (ADR-0014).
                lon, lat = Transformer.from_crs(crs, 4326, always_xy=True).transform(
                    fuel.bounds.left, fuel.bounds.top
                )
            info = LandscapeInfo(
                id=path.parent.name,
                origin=Ignition(lat=lat, lon=lon),
                **{key: data[key] for key in ("name", "rows", "cols", "cell_size_m")},
            )
            return Landscape(path.parent, info, crs)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise DomainError(
                ErrorCode.service_unavailable, 503, "Landscape metadata unavailable"
            ) from exc

    def get(self, landscape_id: str) -> Landscape:
        for item in self.all():
            if item.info.id == landscape_id:
                return item
        raise DomainError(ErrorCode.landscape_not_found, 404)
