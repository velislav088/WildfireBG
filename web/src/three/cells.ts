// SPDX-License-Identifier: GPL-3.0-or-later
// Cells of a baked relief (T-088) and points on the map. The relief, like its landscape, is a grid
// in UTM (the bake's `crs` and `bounds_utm`), so a point is projected the way the API projects an
// ignition (api/wildfirebg_api/landscapes.py, pyproj): a cell here is the cell the engine burns.
// The rectangle the map shows (map/bounds.ts) is only the grid's envelope in degrees, up to about
// 400 m wider at Kresna's corners, so it is not used for this. Rows run south from the north edge,
// columns east from the west edge, and (row, col) is the centre of a cell, as in the relief's mesh.
// No three.js here, so the map page's first screen can load it, with the WebGL check that decides
// whether a relief is shown.
import type { Point } from '../api/types';

export interface Cell {
  row: number;
  col: number;
}

/** The landscapes with a baked relief in public/terrain/. */
export const RELIEF_LANDSCAPES: readonly string[] = ['kresna'];

/** A north-up UTM grid on WGS 84. */
export interface ReliefGrid {
  zone: number;
  /** Easting of the west edge and northing of the north edge, metres. */
  west: number;
  north: number;
  /** Cell size in metres. */
  size: number;
  rows: number;
  cols: number;
}

/**
 * The grid of a baked relief, or of its landscape when `rows` and `cols` are given (the bake halves
 * the API's grid). Null for a projection other than WGS 84 / UTM north.
 */
export function reliefGrid(
  meta: { crs: string; bounds_utm: [number, number, number, number]; rows: number; cols: number },
  rows = meta.rows,
  cols = meta.cols,
): ReliefGrid | null {
  const zone = /^EPSG:326(\d{2})$/.exec(meta.crs);
  if (!zone) return null;
  const [west, , east, north] = meta.bounds_utm;
  return { zone: Number(zone[1]), west, north, size: (east - west) / cols, rows, cols };
}

// WGS 84 and the UTM constants.
const A = 6378137;
const F = 1 / 298.257223563;
const E2 = F * (2 - F);
const EP2 = E2 / (1 - E2);
const K0 = 0.9996;
const FALSE_EASTING = 500000;
const M1 = 1 - E2 / 4 - (3 * E2 ** 2) / 64 - (5 * E2 ** 3) / 256;
const M2 = (3 * E2) / 8 + (3 * E2 ** 2) / 32 + (45 * E2 ** 3) / 1024;
const M3 = (15 * E2 ** 2) / 256 + (45 * E2 ** 3) / 1024;
const M4 = (35 * E2 ** 3) / 3072;
const RAD = Math.PI / 180;

const meridian = (zone: number): number => (zone * 6 - 183) * RAD;

/** Latitude and longitude to UTM easting and northing (Snyder 1987, centimetres near a zone). */
export function toUtm(point: Point, zone: number): { x: number; y: number } {
  const phi = point.lat * RAD;
  const sin = Math.sin(phi);
  const cos = Math.cos(phi);
  const tan = Math.tan(phi);
  const n = A / Math.sqrt(1 - E2 * sin * sin);
  const t = tan * tan;
  const c = EP2 * cos * cos;
  const a = cos * (point.lon * RAD - meridian(zone));
  const m =
    A * (M1 * phi - M2 * Math.sin(2 * phi) + M3 * Math.sin(4 * phi) - M4 * Math.sin(6 * phi));
  return {
    x:
      FALSE_EASTING +
      K0 *
        n *
        (a +
          ((1 - t + c) * a ** 3) / 6 +
          ((5 - 18 * t + t * t + 72 * c - 58 * EP2) * a ** 5) / 120),
    y:
      K0 *
      (m +
        n *
          tan *
          ((a * a) / 2 +
            ((5 - t + 9 * c + 4 * c * c) * a ** 4) / 24 +
            ((61 - 58 * t + t * t + 600 * c - 330 * EP2) * a ** 6) / 720)),
  };
}

/** UTM easting and northing (northern hemisphere) to latitude and longitude. */
export function fromUtm(x: number, y: number, zone: number): Point {
  const mu = y / K0 / (A * M1);
  const e1 = (1 - Math.sqrt(1 - E2)) / (1 + Math.sqrt(1 - E2));
  const phi1 =
    mu +
    ((3 * e1) / 2 - (27 * e1 ** 3) / 32) * Math.sin(2 * mu) +
    ((21 * e1 ** 2) / 16 - (55 * e1 ** 4) / 32) * Math.sin(4 * mu) +
    ((151 * e1 ** 3) / 96) * Math.sin(6 * mu) +
    ((1097 * e1 ** 4) / 512) * Math.sin(8 * mu);
  const sin = Math.sin(phi1);
  const cos = Math.cos(phi1);
  const tan = Math.tan(phi1);
  const c = EP2 * cos * cos;
  const t = tan * tan;
  const n = A / Math.sqrt(1 - E2 * sin * sin);
  const r = (A * (1 - E2)) / (1 - E2 * sin * sin) ** 1.5;
  const d = (x - FALSE_EASTING) / (n * K0);
  const lat =
    phi1 -
    ((n * tan) / r) *
      ((d * d) / 2 -
        ((5 + 3 * t + 10 * c - 4 * c * c - 9 * EP2) * d ** 4) / 24 +
        ((61 + 90 * t + 298 * c + 45 * t * t - 252 * EP2 - 3 * c * c) * d ** 6) / 720);
  const lon =
    meridian(zone) +
    (d -
      ((1 + 2 * t + c) * d ** 3) / 6 +
      ((5 - 2 * c + 28 * t - 3 * c * c + 8 * EP2 + 24 * t * t) * d ** 5) / 120) /
      cos;
  return { lat: lat / RAD, lon: lon / RAD };
}

/** The centre of a cell (fractions allowed), as a point on the map. */
export function cellToPoint(grid: ReliefGrid, cell: Cell): Point {
  return fromUtm(
    grid.west + (cell.col + 0.5) * grid.size,
    grid.north - (cell.row + 0.5) * grid.size,
    grid.zone,
  );
}

/** Where a point falls on the grid, in fractional cells (centres at whole numbers), or null. */
export function pointToPosition(grid: ReliefGrid, point: Point): Cell | null {
  const { x, y } = toUtm(point, grid.zone);
  const col = (x - grid.west) / grid.size;
  const row = (grid.north - y) / grid.size;
  if (!(row >= 0 && row <= grid.rows && col >= 0 && col <= grid.cols)) return null;
  return { row: row - 0.5, col: col - 0.5 };
}

/** The cell a point falls in, as the engine would choose it, or null outside the grid. */
export function pointToCell(grid: ReliefGrid, point: Point): Cell | null {
  const at = pointToPosition(grid, point);
  if (!at) return null;
  return {
    row: Math.min(grid.rows - 1, Math.floor(at.row + 0.5)),
    col: Math.min(grid.cols - 1, Math.floor(at.col + 0.5)),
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
