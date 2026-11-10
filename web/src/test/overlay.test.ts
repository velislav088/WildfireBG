// SPDX-License-Identifier: GPL-3.0-or-later
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { colorRamp, legendGradient } from '../map/colorRamp';
import { gridBounds, insideBounds } from '../map/bounds';
import { decodeProbability } from '../map/decoder';

const grid = { rows: 64, cols: 64, cell_size_m: 30, origin: { lat: 42.7, lon: 25.5 } };

describe('probability ramp', () => {
  it('makes zero transparent and uses a sequential viridis-like ramp through one', () => {
    expect(colorRamp(0)).toEqual([0, 0, 0, 0]);
    expect(colorRamp(0.5)).toEqual([33, 145, 140, 255]);
    expect(colorRamp(1)).toEqual([253, 231, 37, 255]);
    expect(legendGradient).toContain('253, 231, 37');
    expect(legendGradient).toContain('68, 1, 84');
  });
  it.each([NaN, Infinity, -0.1, 1.1])('rejects invalid probability %s', (value) => {
    expect(() => colorRamp(value)).toThrow();
  });
});

describe('grid placement', () => {
  it('uses the confirmed north-west origin and scales longitude by latitude', () => {
    const [[south, west], [north, east]] = gridBounds(grid);
    expect(north).toBe(42.7);
    expect(west).toBe(25.5);
    expect(south).toBeCloseTo(42.7 - (64 * 30) / 111320, 8);
    expect(east).toBeCloseTo(25.5 + (64 * 30) / (111320 * Math.cos((42.7 * Math.PI) / 180)), 8);
  });
  it('uses the API bounds when they are valid, and falls back to the origin otherwise', () => {
    const bounds = { south: 42.6, west: 25.4, north: 42.7, east: 25.6 };
    expect(gridBounds({ ...grid, bounds })).toEqual([
      [42.6, 25.4],
      [42.7, 25.6],
    ]);
    const computed = gridBounds(grid);
    expect(gridBounds({ ...grid, bounds: { ...bounds, south: 42.8 } })).toEqual(computed);
    expect(gridBounds({ ...grid, bounds: { ...bounds, west: NaN } })).toEqual(computed);
  });
  it('tells whether a point is inside the rectangle, edges included', () => {
    const view = gridBounds({
      ...grid,
      bounds: { south: 42.6, west: 25.4, north: 42.7, east: 25.6 },
    });
    expect(insideBounds(view, { lat: 42.65, lon: 25.5 })).toBe(true);
    expect(insideBounds(view, { lat: 42.7, lon: 25.4 })).toBe(true);
    expect(insideBounds(view, { lat: 42.71, lon: 25.5 })).toBe(false);
    expect(insideBounds(view, { lat: 42.65, lon: 25.7 })).toBe(false);
  });
  it('rejects invalid grids', () => {
    expect(() => gridBounds({ ...grid, rows: 0 })).toThrow();
  });
});

describe('real tiny GeoTIFF decoder', () => {
  it('decodes float32 pixels, grid bounds and alpha without reversing rows', async () => {
    const bytes = readFileSync(resolve('src/test/fixtures/burn_probability.tif'));
    expect(bytes.length).toBeLessThan(50000);
    const raster = await decodeProbability(Uint8Array.from(bytes).buffer, grid);
    expect([raster.width, raster.height]).toEqual([64, 64]);
    expect(Array.from(raster.rgba.slice(0, 4))).toEqual([0, 0, 0, 0]);
    const center = (32 * 64 + 32) * 4;
    expect(Array.from(raster.rgba.slice(center, center + 4))).toEqual(colorRamp(1));
    expect(raster.bounds).toEqual(gridBounds(grid));
  });
  it('rejects corrupt data and mismatched dimensions', async () => {
    await expect(decodeProbability(new ArrayBuffer(4), grid)).rejects.toMatchObject({
      code: 'engine_error',
    });
    const bytes = readFileSync(resolve('src/test/fixtures/burn_probability.tif'));
    await expect(
      decodeProbability(Uint8Array.from(bytes).buffer, { ...grid, rows: 32 }),
    ).rejects.toMatchObject({ code: 'engine_error' });
  });
});
