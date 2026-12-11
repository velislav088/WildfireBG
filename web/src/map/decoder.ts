// SPDX-License-Identifier: GPL-3.0-or-later
import { fromArrayBuffer } from 'geotiff';
import { ApiError } from '../api/client';
import type { Result } from '../api/types';
import { gridBounds, type Bounds } from './bounds';
import { colorRamp } from './colorRamp';
import type { TimeScale } from './moment';
import { createStepStore } from './stepStore';
import { buildTimeline, type Frames } from './timeline';

export interface DecodedRaster {
  width: number;
  height: number;
  rgba: Uint8ClampedArray;
  /** The burn probability of every cell, row by row. */
  values: Float32Array;
  bounds: Bounds;
  /** Set when the run has an arrival-time raster: the overlay then follows the moment (T-053). */
  frames?: Frames;
  /** The run's time scale (ADR-0029), kept with its result so that Undo restores both together;
   *  null when the run has no valid time fields. */
  time?: TimeScale | null;
  /** The run's length in steps, or null when it cannot be known. */
  steps?: number | null;
  /** The run is flagged outside the calibrated domain, with or without a time scale. */
  outside?: boolean;
}
const MAX_RASTER_PIXELS = 2048 * 2048;

/** Reads a single-band float32 raster on the result's grid (the ADR-0012 GeoTIFF subset). */
async function readFloats(
  buffer: ArrayBuffer,
  grid: Result['grid'],
  signal?: AbortSignal,
): Promise<Float32Array> {
  const file = await fromArrayBuffer(buffer, signal);
  const image = await file.getImage();
  const width = image.getWidth();
  const height = image.getHeight();
  if (
    width !== grid.cols ||
    height !== grid.rows ||
    width * height > MAX_RASTER_PIXELS ||
    image.getSamplesPerPixel() !== 1 ||
    image.getSampleFormat() !== 3 ||
    image.getBitsPerSample() !== 32
  ) {
    throw new ApiError('engine_error');
  }
  const values = await image.readRasters({ interleave: true, signal });
  if (!ArrayBuffer.isView(values)) throw new ApiError('engine_error');
  return values as Float32Array;
}

export async function decodeProbability(
  buffer: ArrayBuffer,
  grid: Result['grid'],
  signal?: AbortSignal,
): Promise<DecodedRaster> {
  try {
    const bounds = gridBounds(grid);
    const probabilities = await readFloats(buffer, grid, signal);
    const rgba = new Uint8ClampedArray(probabilities.length * 4);
    for (let index = 0; index < probabilities.length; index++) {
      rgba.set(colorRamp(probabilities[index]), index * 4);
    }
    return { width: grid.cols, height: grid.rows, rgba, values: probabilities, bounds };
  } catch {
    throw new ApiError('engine_error');
  }
}

/** Everything the overlay and the time control need once both rasters of a run are decoded. */
export function makeFrames(
  probability: DecodedRaster,
  arrival: Float32Array,
  maxSteps: number,
  cellSizeM: number,
): Frames {
  return {
    arrival,
    timeline: buildTimeline(
      probability.values,
      arrival,
      maxSteps,
      (cellSizeM * cellSizeM) / 10_000,
    ),
    // A new result shows the whole run, which is the static picture; play starts from the start.
    store: createStepStore(maxSteps),
  };
}

/** The mean arrival step of every cell (ADR-0021): 0 at the ignition cell, -1 where nothing burned. */
export async function decodeArrival(
  buffer: ArrayBuffer,
  grid: Result['grid'],
  signal?: AbortSignal,
): Promise<Float32Array> {
  try {
    return await readFloats(buffer, grid, signal);
  } catch {
    throw new ApiError('engine_error');
  }
}
