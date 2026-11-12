# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import json
import logging
import math
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import rasterio
from pyproj import Transformer
from rasterio.crs import CRS

from .models import Bounds, DomainError, ErrorCode, Grid, Ignition, LandscapeInfo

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
            bounds=self.info.bounds,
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

    def servable(self) -> list[str]:
        """Ids of landscapes a worker may claim runs for (ADR-0019).

        Both rasters must exist, and their SHA-256 must match ``checksums`` in the manifest. A
        mismatch is logged as ``landscape_checksum_mismatch`` and leaves that landscape out. A
        manifest without ``checksums`` cannot be checked and is served. The first root that has
        an id wins, as in ``all``. Hashing reads both rasters, so call this on a schedule and not
        per claim.
        """
        ids: list[str] = []
        seen: set[str] = set()
        for root in self.roots:
            for path in sorted(root.glob("*/manifest.json")):
                landscape_id = path.parent.name
                if landscape_id in seen:
                    continue
                seen.add(landscape_id)
                if not all((path.parent / name).is_file() for name in RASTERS):
                    logger.info("Skipping landscape %s: rasters not built", path.parent)
                    continue
                if self._checksums_match(path):
                    ids.append(landscape_id)
        return ids

    @staticmethod
    def _checksums_match(manifest: Path) -> bool:
        try:
            expected = json.loads(manifest.read_text()).get("checksums")
        except (OSError, ValueError):
            logger.warning(
                json.dumps({"event": "landscape_manifest_unreadable", "id": manifest.parent.name})
            )
            return False
        if not isinstance(expected, dict):
            return True
        for name in RASTERS:
            digest = hashlib.sha256()
            with (manifest.parent / name).open("rb") as handle:
                for block in iter(lambda: handle.read(1 << 20), b""):
                    digest.update(block)
            if digest.hexdigest() != expected.get(name):
                logger.warning(
                    json.dumps(
                        {
                            "event": "landscape_checksum_mismatch",
                            "id": manifest.parent.name,
                            "file": name,
                        }
                    )
                )
                return False
        return True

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
                # Kresna records its WGS84 envelope in the manifest. Older synthetic
                # manifests omit it: compute the same four-corner envelope from the grid.
                if "bounds" in data:
                    west, south, east, north = data["bounds"]["lonlat"]
                else:
                    corners = [
                        Transformer.from_crs(crs, 4326, always_xy=True).transform(x, y)
                        for x in (fuel.bounds.left, fuel.bounds.right)
                        for y in (fuel.bounds.bottom, fuel.bounds.top)
                    ]
                    west = min(x for x, _ in corners)
                    east = max(x for x, _ in corners)
                    south = min(y for _, y in corners)
                    north = max(y for _, y in corners)
                bounds = Bounds(south=south, west=west, north=north, east=east)
                if not (bounds.south < bounds.north and bounds.west < bounds.east):
                    raise ValueError("Invalid landscape bounds")
            info = LandscapeInfo(
                id=path.parent.name,
                origin=Ignition(lat=lat, lon=lon),
                bounds=bounds,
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
