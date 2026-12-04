// SPDX-License-Identifier: GPL-3.0-or-later
// Cells of a baked relief (T-088) and points on the map. The relief covers exactly the extent of
// its landscape, so a cell maps to the map rectangle the 2D overlay also uses (map/bounds.ts):
// rows run south from the north edge and columns east from the west edge. No three.js here, so the
// map page's first screen can load it, with the WebGL check that decides whether a relief is shown.
import type { Point } from '../api/types';
import type { Bounds } from '../map/bounds';

export interface Cell {
  row: number;
  col: number;
}

/** The landscapes with a baked relief in public/terrain/. */
export const RELIEF_LANDSCAPES: readonly string[] = ['kresna'];

/** The centre of a cell, as a point on the map. */
export function cellToPoint(bounds: Bounds, rows: number, cols: number, cell: Cell): Point {
  const [[south, west], [north, east]] = bounds;
  return {
    lat: north - ((cell.row + 0.5) / rows) * (north - south),
    lon: west + ((cell.col + 0.5) / cols) * (east - west),
  };
}

/** The cell a point falls in, or null outside the rectangle. */
export function pointToCell(bounds: Bounds, rows: number, cols: number, point: Point): Cell | null {
  const [[south, west], [north, east]] = bounds;
  if (point.lat < south || point.lat > north || point.lon < west || point.lon > east) return null;
  return {
    row: Math.min(rows - 1, Math.floor(((north - point.lat) / (north - south)) * rows)),
    col: Math.min(cols - 1, Math.floor(((point.lon - west) / (east - west)) * cols)),
  };
}

/** WebGL is there and the device is not a weak one; a projector laptop gets the flat view. */
export function canUse3d(): boolean {
  if (typeof window === 'undefined' || typeof document === 'undefined') return false;
  const nav = navigator as Navigator & { deviceMemory?: number };
  if (
    (nav.deviceMemory !== undefined && nav.deviceMemory <= 2) ||
    (nav.hardwareConcurrency || 4) <= 2
  )
    return false;
  try {
    const canvas = document.createElement('canvas');
    return Boolean(canvas.getContext('webgl2') ?? canvas.getContext('webgl'));
  } catch {
    return false;
  }
}
