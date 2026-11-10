// SPDX-License-Identifier: GPL-3.0-or-later
import { ApiError } from '../api/client';
import type { GeoBounds, Point, Result } from '../api/types';

export type Bounds = [[number, number], [number, number]];
const METRES_PER_DEGREE_LATITUDE = 111320;

function validEnvelope(value: GeoBounds | undefined): value is GeoBounds {
  return (
    value !== undefined &&
    [value.south, value.west, value.north, value.east].every(Number.isFinite) &&
    value.south < value.north &&
    value.west < value.east &&
    value.south >= -90 &&
    value.north <= 90 &&
    value.west >= -180 &&
    value.east <= 180
  );
}

/** True when the point lies inside the display rectangle (edges included). */
export function insideBounds(view: Bounds, point: Point): boolean {
  const [[south, west], [north, east]] = view;
  return point.lat >= south && point.lat <= north && point.lon >= west && point.lon <= east;
}

/**
 * The rectangle of a grid on the map. Uses the API's `bounds` (ADR-0016) when it is present and
 * valid, and otherwise the local approximation from the north-west origin (ADR-0014).
 */
export function gridBounds(grid: Result['grid']): Bounds {
  if (validEnvelope(grid.bounds)) {
    return [
      [grid.bounds.south, grid.bounds.west],
      [grid.bounds.north, grid.bounds.east],
    ];
  }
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
  // Fallback for a response without `bounds`: origin is the north-west outer corner (ADR-0014),
  // rows run south and columns east. A local metres-to-degrees approximation.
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
