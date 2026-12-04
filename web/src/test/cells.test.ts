// SPDX-License-Identifier: GPL-3.0-or-later
// The relief's cells and the map's points (T-088): a cell's centre falls back in the same cell, the
// corners are the right ones, and a point outside the landscape has no cell.
import { describe, expect, it } from 'vitest';
import type { Bounds } from '../map/bounds';
import { cellToPoint, pointToCell } from '../three/cells';

const bounds: Bounds = [
  [41.72916, 23.055179],
  [41.870869, 23.244562],
];

describe('cells and points', () => {
  it('puts row 0, column 0 at the north-west corner', () => {
    const p = cellToPoint(bounds, 256, 256, { row: 0, col: 0 });
    expect(p.lat).toBeLessThan(41.870869);
    expect(p.lat).toBeGreaterThan(41.870869 - (41.870869 - 41.72916) / 256);
    expect(p.lon).toBeGreaterThan(23.055179);
    expect(p.lon).toBeLessThan(23.055179 + (23.244562 - 23.055179) / 256);
  });

  it('round-trips every cell of a small grid', () => {
    for (let row = 0; row < 7; row += 1) {
      for (let col = 0; col < 5; col += 1) {
        expect(pointToCell(bounds, 7, 5, cellToPoint(bounds, 7, 5, { row, col }))).toEqual({
          row,
          col,
        });
      }
    }
  });

  it('keeps the far edges in the last cell', () => {
    expect(pointToCell(bounds, 256, 256, { lat: 41.72916, lon: 23.244562 })).toEqual({
      row: 255,
      col: 255,
    });
  });

  it('has no cell outside the landscape', () => {
    expect(pointToCell(bounds, 256, 256, { lat: 41.9, lon: 23.1 })).toBeNull();
    expect(pointToCell(bounds, 256, 256, { lat: 41.8, lon: 23.0 })).toBeNull();
  });
});
