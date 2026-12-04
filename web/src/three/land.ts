// SPDX-License-Identifier: GPL-3.0-or-later
// The landscape of the 3D views (T-088), read from the static files baked by
// scripts/docs/bake_web_terrain.py into public/terrain/<landscape>/. The API serves no elevation
// (docs/api.md, contract v1), so these files are the only source of relief. Nothing here imports
// three.js: the decoding, the hillshade and the replay arithmetic are plain functions, tested in
// src/test/land.test.ts, and the first screen of a page pays for none of the 3D code.
import { colorRamp } from '../map/colorRamp';

/** A ring of the observed scar as [row, column] points, in continuous cell coordinates. */
export type Ring = [number, number][];

export interface LandMeta {
  rows: number;
  cols: number;
  cell_size_m: number;
  bounds_utm: [number, number, number, number];
  elevation: { min: number; max: number };
  ignition: { row: number; col: number };
  wind: { speed_ms: number; toward_deg: number };
  demo: { seed: number; size: number; max_steps: number };
  scar: { area_ha: number; rings: Ring[] };
}

export interface Land {
  meta: LandMeta;
  rows: number;
  cols: number;
  /** Metres above sea level, row-major from the north-west corner. */
  elevation: Float32Array;
  fuel: Uint8Array;
  /** Burn probability of the demo run, 0..1. */
  probability: Float32Array;
  /** Mean arrival of the demo run in steps, -1 where no member burnt the cell. */
  arrival: Float32Array;
  /** Hillshade, 0..1, light from the north-west at 45 degrees. */
  shade: Float32Array;
}

/** A 16-bit value packed by the bake as two 8-bit channels: red the high byte, green the low. */
export function unpack16(rgba: ArrayLike<number>, count: number): Uint16Array {
  const out = new Uint16Array(count);
  for (let i = 0; i < count; i++) out[i] = (rgba[i * 4]! << 8) | rgba[i * 4 + 1]!;
  return out;
}

export function decodeElevation(raw: Uint16Array, min: number, max: number): Float32Array {
  const out = new Float32Array(raw.length);
  for (let i = 0; i < raw.length; i++) out[i] = min + (raw[i]! / 65535) * (max - min);
  return out;
}

/** Arrival as baked: 0 for never, otherwise steps * 100 + 1. */
export function decodeArrival(raw: Uint16Array): Float32Array {
  const out = new Float32Array(raw.length);
  for (let i = 0; i < raw.length; i++) out[i] = raw[i] === 0 ? -1 : (raw[i]! - 1) / 100;
  return out;
}

export function hillshade(
  elevation: Float32Array,
  rows: number,
  cols: number,
  cell: number,
): Float32Array {
  const shade = new Float32Array(rows * cols);
  const azimuth = (315 * Math.PI) / 180;
  const altitude = Math.PI / 4;
  const lx = Math.sin(azimuth) * Math.cos(altitude);
  const ly = -Math.cos(azimuth) * Math.cos(altitude);
  const lz = Math.sin(altitude);
  const at = (r: number, c: number): number =>
    elevation[Math.max(0, Math.min(rows - 1, r)) * cols + Math.max(0, Math.min(cols - 1, c))]!;
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const dx = (at(r, c + 1) - at(r, c - 1)) / (2 * cell);
      const dy = (at(r - 1, c) - at(r + 1, c)) / (2 * cell);
      shade[r * cols + c] = Math.max(0, (-dx * lx - dy * ly + lz) / Math.hypot(dx, dy, 1));
    }
  }
  return shade;
}

/**
 * The data layer at a moment of the replay: a cell is drawn in its burn-probability colour once
 * the mean arrival of the demo run has reached it. At step >= max_steps it is the whole result.
 */
export function paintReplay(
  land: Pick<Land, 'probability' | 'arrival'>,
  step: number,
  out: Uint8ClampedArray,
): number {
  let shown = 0;
  for (let i = 0; i < land.probability.length; i++) {
    const p = land.probability[i]!;
    const a = land.arrival[i]!;
    const o = i * 4;
    if (p > 0 && a >= 0 && a <= step) {
      const [r, g, b] = colorRamp(Math.min(1, p));
      out[o] = r;
      out[o + 1] = g;
      out[o + 2] = b;
      out[o + 3] = 235;
      shown++;
    } else {
      out[o + 3] = 0;
    }
  }
  return shown;
}

/** Hectares of the cells the replay shows, at the baked cell size. */
export function hectares(cells: number, cellSize: number): number {
  return (cells * cellSize * cellSize) / 10_000;
}

async function pixels(url: string, count: number): Promise<Uint8ClampedArray> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
  const bitmap = await createImageBitmap(await response.blob(), {
    colorSpaceConversion: 'none',
    premultiplyAlpha: 'none',
  });
  const canvas = document.createElement('canvas');
  canvas.width = bitmap.width;
  canvas.height = bitmap.height;
  const g = canvas.getContext('2d', { willReadFrequently: true });
  if (!g) throw new Error('no 2D canvas');
  g.drawImage(bitmap, 0, 0);
  const data = g.getImageData(0, 0, bitmap.width, bitmap.height).data;
  if (data.length !== count * 4) throw new Error(`${url}: unexpected size`);
  return data;
}

const cache = new Map<string, Promise<Land>>();

/** Loads public/terrain/<name>/ once per page. */
export function loadLand(name = 'kresna'): Promise<Land> {
  let pending = cache.get(name);
  if (!pending) {
    pending = (async () => {
      const base = `${import.meta.env.BASE_URL}terrain/${name}/`;
      const response = await fetch(`${base}meta.json`);
      if (!response.ok) throw new Error(`${base}meta.json: HTTP ${response.status}`);
      const meta = (await response.json()) as LandMeta;
      const n = meta.rows * meta.cols;
      const [height, fuel, probability, arrival] = await Promise.all([
        pixels(`${base}height.png`, n),
        pixels(`${base}fuel.png`, n),
        pixels(`${base}probability.png`, n),
        pixels(`${base}arrival.png`, n),
      ]);
      const elevation = decodeElevation(
        unpack16(height, n),
        meta.elevation.min,
        meta.elevation.max,
      );
      const channel = (rgba: Uint8ClampedArray): Uint8Array => {
        const out = new Uint8Array(n);
        for (let i = 0; i < n; i++) out[i] = rgba[i * 4]!;
        return out;
      };
      const p = channel(probability);
      const probabilityF = new Float32Array(n);
      for (let i = 0; i < n; i++) probabilityF[i] = p[i]! / 255;
      return {
        meta,
        rows: meta.rows,
        cols: meta.cols,
        elevation,
        fuel: channel(fuel),
        probability: probabilityF,
        arrival: decodeArrival(unpack16(arrival, n)),
        shade: hillshade(elevation, meta.rows, meta.cols, meta.cell_size_m),
      };
    })();
    pending.catch(() => cache.delete(name));
    cache.set(name, pending);
  }
  return pending;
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
