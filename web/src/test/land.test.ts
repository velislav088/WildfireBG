// SPDX-License-Identifier: GPL-3.0-or-later
// The 3D views' data (T-088): the baked files decode to the values the bake wrote, the replay
// paints exactly the cells the mean arrival has reached, and the files in public/ match their meta.
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { afterEach, describe, expect, it, vi } from 'vitest';
import {
  canUse3d,
  decodeArrival,
  decodeElevation,
  hectares,
  hillshade,
  loadLand,
  paintReplay,
  unpack16,
} from '../three/land';
import { KRESNA } from '../learn/facts';

const files = vi.hoisted(() => ({ meta: {} as Record<string, unknown> }));
vi.mock('../api/terrain', () => ({
  terrainBase: (name: string) => `/terrain/${name}/`,
  fetchTerrainMeta: async () => files.meta,
  fetchTerrainImage: async (url: string) => url,
}));

describe('decoding', () => {
  it('unpacks the red high byte and the green low byte', () => {
    const rgba = [0x12, 0x34, 0, 255, 0xff, 0xff, 0, 255, 0, 0, 0, 255];
    expect(Array.from(unpack16(rgba, 3))).toEqual([0x1234, 0xffff, 0]);
  });

  it('maps 0 and 65535 to the ends of the elevation range', () => {
    const e = decodeElevation(Uint16Array.from([0, 65535, 32768]), 175, 1747.2);
    expect(e[0]).toBeCloseTo(175, 3);
    expect(e[1]).toBeCloseTo(1747.2, 3);
    expect(e[2]).toBeCloseTo(175 + (32768 / 65535) * 1572.2, 2);
  });

  it('reads 0 as never and steps * 100 + 1 as the step', () => {
    expect(Array.from(decodeArrival(Uint16Array.from([0, 1, 4001, 12346])))).toEqual(
      [-1, 0, 40, 123.45].map((v) => Math.fround(v)),
    );
  });

  it('reads a baked scale: 3 hours of 6 s steps fit at scale 10', () => {
    expect(Array.from(decodeArrival(Uint16Array.from([0, 18001]), 10))).toEqual([-1, 1800]);
    expect(Array.from(decodeArrival(Uint16Array.from([40001])))).toEqual([400]);
  });
});

describe('loading a bake', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it.each([
    ['its own scale', { scale: 10 }, 1800],
    ['no scale, as the first bakes', undefined, 180],
  ])('decodes the arrival with %s', async (name, arrival, steps) => {
    files.meta = { rows: 1, cols: 1, cell_size_m: 60, elevation: { min: 0, max: 1 }, arrival };
    vi.stubGlobal('createImageBitmap', async () => ({ width: 1, height: 1 }));
    // Every image is one pixel that holds 18,001 in its red and green bytes.
    const data = Uint8ClampedArray.from([18001 >> 8, 18001 & 255, 0, 255]);
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue({
      drawImage: () => {},
      getImageData: () => ({ data }),
    } as unknown as null);
    const land = await loadLand(name);
    expect(land.arrival[0]).toBeCloseTo(steps, 2);
  });
});

describe('the replay', () => {
  const land = {
    probability: Float32Array.from([0, 0.2, 1, 0.6]),
    arrival: Float32Array.from([-1, 10, 0, 300]),
  };

  it('shows a burnt cell once its mean arrival has passed, and nothing else', () => {
    const out = new Uint8ClampedArray(16);
    expect(paintReplay(land, 5, out)).toBe(1);
    expect([out[3], out[7], out[11], out[15]]).toEqual([0, 0, 235, 0]);
    expect(paintReplay(land, 400, out)).toBe(3);
    expect(paintReplay(land, -1, out)).toBe(0);
  });

  it('turns cells into hectares', () => {
    expect(hectares(100, 60)).toBe(36);
  });
});

it('lights a flat plane evenly', () => {
  const shade = hillshade(new Float32Array(9).fill(500), 3, 3, 60);
  expect(new Set(Array.from(shade, (v) => v.toFixed(6))).size).toBe(1);
});

it('falls back to the flat view where there is no WebGL (jsdom)', () => {
  expect(canUse3d()).toBe(false);
});

describe('the baked Kresna files', () => {
  const dir = resolve(__dirname, '../../public/terrain/kresna');
  const meta = JSON.parse(readFileSync(resolve(dir, 'meta.json'), 'utf8'));

  it('are the main run of the report, on a 256 x 256 grid of 60 m cells', () => {
    expect([meta.rows, meta.cols, meta.cell_size_m]).toEqual([256, 256, 60]);
    expect(meta.wind).toEqual({ speed_ms: KRESNA.primaryWind, toward_deg: KRESNA.primaryToward });
    expect(meta.demo.max_steps).toBe(KRESNA.primarySteps);
    expect(meta.demo.size).toBe(500);
    expect(meta.elevation.min).toBeLessThan(meta.elevation.max);
    expect(meta.scar.rings.length).toBeGreaterThan(0);
  });

  it('are PNG files', () => {
    for (const name of ['height', 'fuel', 'probability', 'arrival']) {
      const head = readFileSync(resolve(dir, `${name}.png`)).subarray(0, 8);
      expect(Array.from(head)).toEqual([137, 80, 78, 71, 13, 10, 26, 10]);
    }
  });
});
