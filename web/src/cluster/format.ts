// SPDX-License-Identifier: GPL-3.0-or-later
// Pure helpers for the cluster page: what a device is, how long a run took, which machine is
// fastest. They take no state, so the tests can call them directly.
import type { Worker } from '../api/types';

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

export interface Fastest {
  cpu: Worker | null;
  gpu: Worker | null;
  /** Median time of the fastest processor divided by that of the fastest graphics card. */
  ratio: number | null;
}

/** The fastest machine of each kind among those with a verified median runtime. */
export function fastest(workers: Worker[]): Fastest {
  const pick = (kind: DeviceKind): Worker | null =>
    workers
      .filter((worker) => deviceKind(worker.device) === kind && worker.median_run_ms !== null)
      .reduce<Worker | null>(
        (best, worker) =>
          best === null || (worker.median_run_ms as number) < (best.median_run_ms as number)
            ? worker
            : best,
        null,
      );
  const cpu = pick('cpu');
  const gpu = pick('gpu');
  const ratio =
    cpu && gpu && (gpu.median_run_ms as number) > 0
      ? (cpu.median_run_ms as number) / (gpu.median_run_ms as number)
      : null;
  return { cpu, gpu, ratio };
}
