// SPDX-License-Identifier: GPL-3.0-or-later
import { describe, expect, it } from 'vitest';
import type { Worker } from '../api/types';
import {
  deviceKind,
  formatDuration,
  gpuName,
  MEASURED_SPEEDUP,
  splitRuns,
} from '../cluster/format';
import { FACTS } from '../home/content';

it('quotes the same measured speed-up as the home page', () => {
  expect(MEASURED_SPEEDUP).toEqual({
    low: FACTS.speedupLow,
    high: FACTS.speedupHigh,
    model: FACTS.earlierModel,
  });
});

function worker(name: string, device: string | null, median: number | null): Worker {
  return {
    name,
    device,
    state: 'online',
    last_seen_at: '2026-12-01T10:00:00Z',
    heartbeat_age_s: 1,
    offline_since: null,
    completed_runs: 1,
    median_run_ms: median,
  };
}

describe('deviceKind and gpuName', () => {
  it('tells processors, graphics cards and unverified devices apart', () => {
    expect(deviceKind('cpu')).toBe('cpu');
    expect(deviceKind('cuda:NVIDIA GeForce RTX 5050')).toBe('gpu');
    expect(deviceKind(null)).toBe('unknown');
    expect(deviceKind('tpu')).toBe('unknown');
  });

  it('removes the cuda prefix and surrounding spaces from a card name', () => {
    expect(gpuName('cuda:NVIDIA GeForce RTX 5050')).toBe('NVIDIA GeForce RTX 5050');
    expect(gpuName('cuda:  RTX 3060 ')).toBe('RTX 3060');
  });
});

describe('formatDuration', () => {
  // Intl may put a no-break space between the number and the unit.
  const fmt = (ms: number, language: string): string =>
    formatDuration(ms, language).replace(/\s/g, ' ');

  it('keeps one decimal under ten seconds', () => {
    expect(fmt(2600, 'en')).toBe('2.6 sec');
    expect(fmt(1000, 'en')).toBe('1 sec');
  });

  it('shows a run under one second in milliseconds', () => {
    expect(fmt(20, 'en')).toBe('20 ms');
    expect(fmt(228.5, 'en')).toBe('229 ms');
    expect(fmt(999, 'en')).toBe('999 ms');
    expect(fmt(20, 'bg')).toMatch(/^20 /);
  });

  it('keeps seconds for an age when asked', () => {
    expect(formatDuration(600, 'en', { subSecond: false }).replace(/\s/g, ' ')).toBe('0.6 sec');
  });

  it('uses whole seconds from ten seconds up to two minutes', () => {
    expect(fmt(10000, 'en')).toBe('10 sec');
    expect(fmt(41400, 'en')).toBe('41 sec');
    expect(fmt(119000, 'en')).toBe('119 sec');
  });

  it('switches to minutes from 120 seconds', () => {
    expect(fmt(120000, 'en')).toBe('2 min');
    expect(fmt(150000, 'en')).toBe('2.5 min');
    expect(fmt(1200000, 'en')).toBe('20 min');
  });

  it('follows the language through Intl', () => {
    const expected = new Intl.NumberFormat('bg', {
      style: 'unit',
      unit: 'second',
      unitDisplay: 'short',
      maximumFractionDigits: 1,
    }).format(2.6);
    expect(formatDuration(2600, 'bg')).toBe(expected);
    expect(formatDuration(2600, 'bg')).toContain('2,6');
    expect(formatDuration(2600, 'en')).toContain('2.6');
  });
});

describe('splitRuns', () => {
  const ran = (name: string, runs: number): Worker => ({
    ...worker(name, null, null),
    completed_runs: runs,
  });

  it('splits the total of the juror case into the listed machines and the rest', () => {
    // 3 December 2026: /v1/stats said 44, the three cards said 1 + 22 + 15 (T-094).
    expect(splitRuns(44, [ran('cpu', 1), ran('gtx', 22), ran('rtx', 15)])).toEqual({
      listed: 38,
      other: 6,
    });
  });

  it('has no rest when the cards add up to the total', () => {
    expect(splitRuns(37, [ran('a', 22), ran('b', 15)])).toEqual({ listed: 37, other: 0 });
  });

  it('never reports a negative rest when the cards briefly count more', () => {
    expect(splitRuns(36, [ran('a', 22), ran('b', 15)])).toEqual({ listed: 37, other: 0 });
  });

  it('counts every run as the rest when no machine is listed', () => {
    expect(splitRuns(5, [])).toEqual({ listed: 0, other: 5 });
  });
});
