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

        Both rasters must exist, and their SHA-256 must match the ``checksums`` pinned in the
        manifest. The check fails closed: a missing, null or malformed ``checksums`` leaves the
        landscape out, like a mismatch (``landscape_checksum_missing``,
        ``landscape_checksum_mismatch``). The first root with both rasters wins an id, as in
        ``all``, so this list and the API's listing never disagree about which copy counts. One
        unreadable landscape is logged and left out; it never stops the others. Hashing reads
        both rasters, so call this on a schedule and not per claim.
        """
        ids: list[str] = []
        seen: set[str] = set()
        for root in self.roots:
            for path in sorted(root.glob("*/manifest.json")):
                landscape_id = path.parent.name
                if landscape_id in seen:
                    continue
                if not all((path.parent / name).is_file() for name in RASTERS):
                    logger.info("Skipping landscape %s: rasters not built", path.parent)
                    continue
                seen.add(landscape_id)
                try:
                    verified = self._checksums_match(path)
                except Exception as exc:
                    # Unreadable manifest or raster, a file removed during the refresh, a
                    # permission error: log it, leave this landscape out, keep the others.
                    logger.warning(
                        json.dumps(
                            {
                                "event": "landscape_unreadable",
                                "id": landscape_id,
                                "error": type(exc).__name__,
                            }
                        )
                    )
                    continue
                if verified:
                    ids.append(landscape_id)
        return ids

    @staticmethod
    def _checksums_match(manifest: Path) -> bool:
        landscape_id = manifest.parent.name
        data = json.loads(manifest.read_text(encoding="utf-8"))
        expected = data.get("checksums") if isinstance(data, dict) else None
        if not isinstance(expected, dict) or not all(
            isinstance(expected.get(name), str) for name in RASTERS
        ):
            logger.warning(json.dumps({"event": "landscape_checksum_missing", "id": landscape_id}))
            return False
        for name in RASTERS:
            digest = hashlib.sha256()
            with (manifest.parent / name).open("rb") as handle:
                for block in iter(lambda: handle.read(1 << 20), b""):
                    digest.update(block)
            if digest.hexdigest() != expected[name]:
                logger.warning(
                    json.dumps(
                        {"event": "landscape_checksum_mismatch", "id": landscape_id, "file": name}
                    )
                )
                return False
        return True

    @staticmethod
    def _load(path: Path) -> Landscape:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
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
        """Load one landscape by id: the first root with both rasters, as in ``all``.

        Only the matching manifest is read, so one unreadable landscape elsewhere cannot make a
        run on a healthy one fail. The id is compared with directory names; it is never joined
        into a path.
        """
        for root in self.roots:
            for path in sorted(root.glob("*/manifest.json")):
                if path.parent.name != landscape_id:
                    continue
                if all((path.parent / name).is_file() for name in RASTERS):
                    return self._load(path)
        raise DomainError(ErrorCode.landscape_not_found, 404)
