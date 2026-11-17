// SPDX-License-Identifier: GPL-3.0-or-later

/** The no-data value of the arrival-time raster (ADR-0021): the cell never burned. */
const NO_ARRIVAL = -1;

/** The step from which a cell is shown: its mean arrival step, rounded up to a slider position. */
export function appearsAt(arrival: number, probability: number, maxSteps: number): number {
  if (arrival >= 0) return Math.min(maxSteps, Math.ceil(arrival));
  // No arrival time but some probability: it cannot be placed in time, so it appears at the end and
  // the last step still equals the static result.
  return probability > 0 ? maxSteps : NO_ARRIVAL;
}

/**
 * Writes the frame for `step` into `target`: the colours of `base` everywhere, and alpha zero where
 * the fire has not arrived yet. Only the alpha channel is touched, so a frame is one pass over the
 * cells. At the last step the frame equals `base`.
 */
export function applyFrame(
  base: Uint8ClampedArray,
  arrival: Float32Array,
  probability: Float32Array,
  maxSteps: number,
  step: number,
  target: Uint8ClampedArray,
): void {
  for (let index = 0; index < arrival.length; index++) {
    const shownFrom = appearsAt(arrival[index], probability[index], maxSteps);
    target[index * 4 + 3] = shownFrom >= 0 && shownFrom <= step ? base[index * 4 + 3] : 0;
  }
}
