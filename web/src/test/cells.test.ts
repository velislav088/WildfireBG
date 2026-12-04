// SPDX-License-Identifier: GPL-3.0-or-later
// The relief's cells and the map's points (T-088): the UTM projection agrees with pyproj, which the
// API uses to choose an ignition cell; a cell's centre falls back in the same cell; a point outside
// the grid has no cell, even inside the grid's envelope in degrees.
import { describe, expect, it } from 'vitest';
import {
  cellToPoint,
  fromUtm,
  pointToCell,
  pointToPosition,
  reliefGrid,
  toUtm,
  type ReliefGrid,
} from '../three/cells';

// Kresna's bake (public/terrain/kresna/meta.json).
const meta = {
  crs: 'EPSG:32634',
  bounds_utm: [670920, 4622130, 686280, 4637490] as [number, number, number, number],
  rows: 256,
  cols: 256,
};
const relief = reliefGrid(meta) as ReliefGrid;
const landscape = reliefGrid(meta, 512, 512) as ReliefGrid;

// pyproj 3, Transformer.from_crs(32634, 4326, always_xy=True).
const REFERENCE = [
  { x: 670920, y: 4637490, lat: 41.870868816, lon: 23.059603909 },
  { x: 686280, y: 4622130, lat: 41.729160235, lon: 23.239741069 },
  { x: 678615, y: 4630065, lat: 41.80233972, lon: 23.150028813 },
];

describe('UTM', () => {
  it('reads the zone and the cell size from the bake', () => {
    expect(relief).toEqual({
      zone: 34,
      west: 670920,
      north: 4637490,
      size: 60,
      rows: 256,
      cols: 256,
    });
    expect(landscape.size).toBe(30);
    expect(reliefGrid({ ...meta, crs: 'EPSG:3035' })).toBeNull();
  });

  it('agrees with pyproj to a few centimetres both ways', () => {
    for (const r of REFERENCE) {
      const p = fromUtm(r.x, r.y, 34);
      expect(Math.abs(p.lat - r.lat)).toBeLessThan(1e-6);
      expect(Math.abs(p.lon - r.lon)).toBeLessThan(1e-6);
      const back = toUtm({ lat: r.lat, lon: r.lon }, 34);
      expect(Math.abs(back.x - r.x)).toBeLessThan(0.05);
      expect(Math.abs(back.y - r.y)).toBeLessThan(0.05);
    }
  });
});

describe('cells and points', () => {
  it('round-trips cells of both grids', () => {
    for (const grid of [relief, landscape]) {
      for (const row of [0, 1, 100, grid.rows - 1]) {
        for (const col of [0, 7, 200, grid.cols - 1]) {
          expect(pointToCell(grid, cellToPoint(grid, { row, col }))).toEqual({ row, col });
        }
      }
    }
  });

  it('gives fractional positions with cell centres at whole numbers', () => {
    const at = pointToPosition(relief, cellToPoint(relief, { row: 123.5, col: 131 }))!;
    expect(at.row).toBeCloseTo(123.5, 3);
    expect(at.col).toBeCloseTo(131, 3);
  });

  it('has no cell outside the grid, even inside its envelope in degrees', () => {
    // The envelope's north-west corner (the API's bounds) is about 370 m west of the grid.
    expect(pointToCell(landscape, { lat: 41.870869, lon: 23.055179 })).toBeNull();
    expect(pointToCell(landscape, { lat: 41.9, lon: 23.1 })).toBeNull();
  });
});
