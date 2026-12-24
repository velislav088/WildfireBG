// SPDX-License-Identifier: GPL-3.0-or-later
// Pure helpers for the cluster page: what a device is, how long a run took, how the finished runs
// split between the listed machines. They take no state, so the tests can call them directly.
// There is deliberately no "fastest machine" helper (T-094): the API does not say how large each
// machine's runs were, and a median over runs of different sizes ranks machines wrongly (the
// processor once looked fastest from a single 20 ms run).
import type { Worker } from '../api/types';

/**
 * The measured like-for-like speed-up of the CUDA engine over one CPU thread on the RTX 5050 laptop
 * GPU: the same simulation on both (report section 4). The same values as `FACTS` in
 * src/home/content.ts, with the model they were measured on; src/test/cluster-format.test.ts checks that they agree. They are copied,
 * not imported: a chunk shared by the home and cluster pages would add its name to the entry
 * script that the map loads (npm run check:budget).
 */
export const MEASURED_SPEEDUP = { low: 9.8, high: 13.4, model: '0.2' } as const;

export type DeviceKind = 'cpu' | 'gpu' | 'unknown';

/** The API names a device `cpu` or `cuda:<device name>`, or null until a worker verified it. */
export function deviceKind(device: string | null): DeviceKind {
  if (device === 'cpu') return 'cpu';
  if (device !== null && device.startsWith('cuda:')) return 'gpu';
  return 'unknown';
}

/** The marketing name of a graphics card, without the `cuda:` prefix. */
export function gpuName(device: string): string {
  return device.slice('cuda:'.length).trim();
}

/**
 * A duration for people: 230 ms, 2.6 s, 41 s, 2.5 min. `milliseconds` is non-negative. Under one
 * second it is shown in milliseconds, so a fast run does not read "0 s"; pass `subSecond: false`
 * for an age, where "0.6 s" is the better reading.
 */
export function formatDuration(
  milliseconds: number,
  language: string,
  { subSecond = true }: { subSecond?: boolean } = {},
): string {
  if (subSecond && milliseconds < 1000) {
    return new Intl.NumberFormat(language, {
      style: 'unit',
      unit: 'millisecond',
      unitDisplay: 'short',
      maximumFractionDigits: 0,
    }).format(milliseconds);
  }
  const seconds = milliseconds / 1000;
  const unit = seconds >= 120 ? 'minute' : 'second';
  const value = unit === 'minute' ? seconds / 60 : seconds;
  return new Intl.NumberFormat(language, {
    style: 'unit',
    unit,
    unitDisplay: 'short',
    maximumFractionDigits: value < 10 ? 1 : 0,
  }).format(value);
}

/** The time of day, with seconds, in the page's language. */
export function formatClock(epochMs: number, language: string): string {
  return new Intl.DateTimeFormat(language, {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  }).format(epochMs);
}

/**
 * How the total of GET /v1/stats splits between the machines listed by GET /v1/workers and the
 * rest. Both count the same retained successful runs, but a machine's count covers only runs
 * captured under its current public name, and only machines seen in the last seven days are
 * listed (docs/api.md). Runs by a renamed or removed machine, or by one without a public name,
 * count in the total and on no card. The two answers are cached separately for a few seconds, so
 * a run that finished between them also shows as a difference (the page's text gives causes only
 * as examples), and the listed sum may briefly exceed the total; the rest is then zero, never
 * negative.
 */
export function splitRuns(total: number, workers: Worker[]): { listed: number; other: number } {
  const listed = workers.reduce((sum, worker) => sum + worker.completed_runs, 0);
  return { listed, other: Math.max(0, total - listed) };
}
