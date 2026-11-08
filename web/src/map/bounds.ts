// SPDX-License-Identifier: GPL-3.0-or-later
import { ApiError } from '../api/client';
import type { Result } from '../api/types';

export type Bounds = [[number, number], [number, number]];
const METRES_PER_DEGREE_LATITUDE = 111320;

export function gridBounds(grid: Result['grid']): Bounds {
  const { rows, cols, cell_size_m: cellSize, origin } = grid;
  if (
    !Number.isSafeInteger(rows) ||
    rows <= 0 ||
    !Number.isSafeInteger(cols) ||
    cols <= 0 ||
    !Number.isFinite(cellSize) ||
    cellSize <= 0 ||
    !Number.isFinite(origin.lat) ||
    Math.abs(origin.lat) >= 90 ||
    !Number.isFinite(origin.lon) ||
    Math.abs(origin.lon) > 180
  ) {
    throw new ApiError('engine_error');
  }
  // T-007's assumption, confirmed by the maintainer: origin is the north-west
  // outer corner; rows run south, columns east. Contract wording remains unchanged.
  // This local metres-to-degrees approximation is explicitly required by the brief.
  const south = origin.lat - (rows * cellSize) / METRES_PER_DEGREE_LATITUDE;
  const east =
    origin.lon +
    (cols * cellSize) / (METRES_PER_DEGREE_LATITUDE * Math.cos((origin.lat * Math.PI) / 180));
  if (south < -90 || east > 180) throw new ApiError('engine_error');
  return [
    [south, origin.lon],
    [origin.lat, east],
  ];
}
