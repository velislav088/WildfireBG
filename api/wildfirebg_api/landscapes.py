# SPDX-License-Identifier: GPL-3.0-or-later
import json
import math
from dataclasses import dataclass
from pathlib import Path

import rasterio
from pyproj import Transformer
from rasterio.crs import CRS

from .models import DomainError, ErrorCode, Grid, Ignition, LandscapeInfo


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
        with rasterio.open(self.directory / "fuel.tif") as raster:
            lon, lat = Transformer.from_crs(self.crs, 4326, always_xy=True).transform(
                raster.bounds.left, raster.bounds.top
            )
        return Grid(
            rows=self.info.rows,
            cols=self.info.cols,
            cell_size_m=self.info.cell_size_m,
            origin=Ignition(lat=lat, lon=lon),
        )


class Landscapes:
    def __init__(self, root: Path) -> None:
        self.root = root

    def all(self) -> list[Landscape]:
        result = []
        for path in sorted(self.root.glob("*/manifest.json")):
            try:
                data = json.loads(path.read_text())
                info = LandscapeInfo(
                    id=path.parent.name,
                    **{key: data[key] for key in ("name", "rows", "cols", "cell_size_m")},
                )
                crs = CRS.from_user_input(data["crs"])
                with rasterio.open(path.parent / "fuel.tif") as fuel:
                    if (fuel.height, fuel.width) != (info.rows, info.cols) or fuel.crs != crs:
                        raise ValueError("Manifest and fuel grid differ")
                result.append(Landscape(path.parent, info, crs))
            except (OSError, ValueError, KeyError, TypeError) as exc:
                raise DomainError(
                    ErrorCode.service_unavailable, 503, "Landscape metadata unavailable"
                ) from exc
        return result

    def get(self, landscape_id: str) -> Landscape:
        for item in self.all():
            if item.info.id == landscape_id:
                return item
        raise DomainError(ErrorCode.landscape_not_found, 404)
