// SPDX-License-Identifier: GPL-3.0-or-later
import type { StepStore } from './stepStore';
import { appearsAt } from './frame';

export interface Timeline {
  /** Last slider position: the length of the run, in steps. */
  maxSteps: number;
  /** Expected burned cells at each step 0..maxSteps (summed burn probability, a running total). */
  cumulative: Float64Array;
  /** Area of one cell, in hectares. */
  cellHa: number;
}

/** What the overlay needs to show a result as a run in time. Stable for the life of a result. */
export interface Frames {
  arrival: Float32Array;
  timeline: Timeline;
  store: StepStore;
}

/**
 * One pass over the two rasters builds everything the area readouts and the chart need: the summed
 * burn probability per arrival step, as a running total. The area at a step is then one lookup.
 */
export function buildTimeline(
  probability: Float32Array,
  arrival: Float32Array,
  maxSteps: number,
  cellHa: number,
): Timeline {
  if (probability.length !== arrival.length) throw new RangeError('rasters differ in size');
  const cumulative = new Float64Array(maxSteps + 1);
  for (let index = 0; index < probability.length; index++) {
    const step = appearsAt(arrival[index], probability[index], maxSteps);
    if (step >= 0) cumulative[step] += probability[index];
  }
  for (let step = 1; step <= maxSteps; step++) cumulative[step] += cumulative[step - 1];
  return { maxSteps, cumulative, cellHa };
}

function clampStep(timeline: Timeline, step: number): number {
  return Math.max(0, Math.min(timeline.maxSteps, Math.round(step)));
}

/** Expected burned area at a step, in hectares. */
export function areaAt(timeline: Timeline, step: number): number {
  return timeline.cumulative[clampStep(timeline, step)] * timeline.cellHa;
}

/** Area added in the last tenth of the run's length, ending at `step`, in hectares. */
export function addedRecently(timeline: Timeline, step: number): number {
  const at = clampStep(timeline, step);
  const window = Math.max(1, Math.round(timeline.maxSteps / 10));
  // Before the first step nothing has burned, so the first window starts from zero.
  return areaAt(timeline, at) - (at - window >= 0 ? areaAt(timeline, at - window) : 0);
}

/** The growth curve as an SVG path in a `width` by `height` box, area upwards and time rightwards. */
export function chartPath(timeline: Timeline, width: number, height: number): string {
  const total = timeline.cumulative[timeline.maxSteps];
  const points: string[] = [];
  // At most one point per pixel column is enough for a line; keep the path short for long runs.
  const stride = Math.max(1, Math.floor(timeline.maxSteps / width));
  for (let step = 0; step <= timeline.maxSteps; step += stride) {
    const x = (step / timeline.maxSteps) * width;
    const y = total > 0 ? height - (timeline.cumulative[step] / total) * height : height;
    points.push(`${step === 0 ? 'M' : 'L'}${x.toFixed(1)} ${y.toFixed(1)}`);
  }
  const lastX = width;
  const lastY = total > 0 ? 0 : height;
  points.push(`L${lastX.toFixed(1)} ${lastY.toFixed(1)}`);
  return points.join(' ');
}

/** The chart's marker position (x in 0..width) for a step. */
export function markerX(timeline: Timeline, step: number, width: number): number {
  return (clampStep(timeline, step) / timeline.maxSteps) * width;
}
