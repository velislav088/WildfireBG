// SPDX-License-Identifier: GPL-3.0-or-later
import { fromArrayBuffer } from 'geotiff';
import { ApiError } from '../api/client';
import type { Result } from '../api/types';
import { gridBounds, type Bounds } from './bounds';
import { colorRamp } from './colorRamp';

export interface DecodedRaster {
  width: number;
  height: number;
  rgba: Uint8ClampedArray;
  bounds: Bounds;
}
const MAX_RASTER_PIXELS = 2048 * 2048;

export async function decodeProbability(
  buffer: ArrayBuffer,
  grid: Result['grid'],
  signal?: AbortSignal,
): Promise<DecodedRaster> {
  try {
    const bounds = gridBounds(grid);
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
    const probabilities = values as Float32Array;
    const rgba = new Uint8ClampedArray(width * height * 4);
    for (let index = 0; index < probabilities.length; index++) {
      rgba.set(colorRamp(probabilities[index]), index * 4);
    }
    return { width, height, rgba, bounds };
  } catch {
    throw new ApiError('engine_error');
  }
}
