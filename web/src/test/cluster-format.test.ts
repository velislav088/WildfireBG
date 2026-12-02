// SPDX-License-Identifier: GPL-3.0-or-later
import { describe, expect, it } from 'vitest';
import type { Worker } from '../api/types';
import { deviceKind, fastest, formatDuration, gpuName } from '../cluster/format';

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

describe('fastest', () => {
  it('picks the fastest processor and the fastest graphics card and divides their medians', () => {
    const result = fastest([
      worker('a', 'cpu', 40000),
      worker('b', 'cpu', 30000),
      worker('c', 'cuda:RTX A', 4000),
      worker('d', 'cuda:RTX B', 3000),
      worker('e', null, 100),
    ]);
    expect(result.cpu?.name).toBe('b');
    expect(result.gpu?.name).toBe('d');
    expect(result.ratio).toBe(10);
  });

  it('ignores workers without a median', () => {
    const result = fastest([
      worker('a', 'cpu', null),
      worker('b', 'cpu', 20000),
      worker('c', 'cuda:RTX', null),
    ]);
    expect(result.cpu?.name).toBe('b');
    expect(result.gpu).toBeNull();
    expect(result.ratio).toBeNull();
  });

  it('has no ratio when the processor is missing', () => {
    const result = fastest([worker('c', 'cuda:RTX', 3000)]);
    expect(result.cpu).toBeNull();
    expect(result.ratio).toBeNull();
  });

  it('has no ratio when the graphics card median is zero', () => {
    const result = fastest([worker('a', 'cpu', 5000), worker('c', 'cuda:RTX', 0)]);
    expect(result.gpu?.name).toBe('c');
    expect(result.ratio).toBeNull();
  });

  it('handles an empty list', () => {
    expect(fastest([])).toEqual({ cpu: null, gpu: null, ratio: null });
  });
});
