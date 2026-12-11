// SPDX-License-Identifier: GPL-3.0-or-later
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import i18n from 'i18next';
import { afterEach, describe, expect, it } from 'vitest';
import '../i18n';
import { formatDuration, formatMoment } from '../map/moment';
import { applyFrame } from '../map/frame';
import { addedRecently, areaAt, buildTimeline, chartPath } from '../map/timeline';

// A 2 x 3 raster: ignition, two cells reached later, one cell that never burned, one reached at a
// fractional mean step, and one with probability but no arrival time (should not happen).
const probability = Float32Array.from([1, 0.5, 0.25, 0, 0.5, 0.25]);
const arrival = Float32Array.from([0, 2, 4, -1, 2.5, -1]);
const cellHa = 0.09;

describe('timeline', () => {
  const timeline = buildTimeline(probability, arrival, 10, cellHa);

  it('sums burn probability by arrival step as a running total', () => {
    expect(timeline.cumulative[0]).toBeCloseTo(1);
    expect(timeline.cumulative[1]).toBeCloseTo(1);
    expect(timeline.cumulative[2]).toBeCloseTo(1.5);
    expect(timeline.cumulative[3]).toBeCloseTo(2); // the 2.5 cell appears at step 3
    expect(timeline.cumulative[4]).toBeCloseTo(2.25);
    expect(timeline.cumulative[9]).toBeCloseTo(2.25);
  });

  it('puts a cell with probability but no arrival at the end, so the last step equals the static area', () => {
    expect(timeline.cumulative[10]).toBeCloseTo(2.5);
    const staticArea = probability.reduce((sum, value) => sum + value, 0) * cellHa;
    expect(areaAt(timeline, 10)).toBeCloseTo(staticArea);
  });

  it('gives the area at a step and the area added in the last tenth of the run', () => {
    expect(areaAt(timeline, 2)).toBeCloseTo(1.5 * cellHa);
    // maxSteps 10, so the window is one step: step 3 minus step 2.
    expect(addedRecently(timeline, 3)).toBeCloseTo(0.5 * cellHa);
    expect(addedRecently(timeline, 0)).toBeCloseTo(1 * cellHa);
    expect(areaAt(timeline, 999)).toBeCloseTo(areaAt(timeline, 10));
    expect(areaAt(timeline, -5)).toBeCloseTo(areaAt(timeline, 0));
  });

  it('flattens: a fire that dies out adds nothing at the end', () => {
    expect(addedRecently(timeline, 9)).toBeCloseTo(0);
  });

  it('draws a frame by changing only alpha, and the last frame equals the static overlay', () => {
    const base = new Uint8ClampedArray(6 * 4);
    for (let cell = 0; cell < 6; cell++)
      base.set([10, 20, 30, probability[cell] > 0 ? 255 : 0], cell * 4);
    const frame = new Uint8ClampedArray(base);
    applyFrame(base, arrival, probability, 10, 2, frame);
    expect(Array.from(frame).filter((_, index) => index % 4 === 3)).toEqual([255, 255, 0, 0, 0, 0]);
    expect(Array.from(frame).filter((_, index) => index % 4 !== 3)).toEqual(
      Array.from(base).filter((_, index) => index % 4 !== 3),
    );
    applyFrame(base, arrival, probability, 10, 10, frame);
    expect(Array.from(frame)).toEqual(Array.from(base));
  });

  it('builds a path that rises and ends flat', () => {
    const path = chartPath(timeline, 100, 40);
    expect(path.startsWith('M0.0')).toBe(true);
    expect(path.endsWith('L100.0 0.0')).toBe(true);
  });

  it('keeps at most one chart point per pixel column, plus the closing point', () => {
    const long = buildTimeline(probability, arrival, 400, cellHa);
    const points = chartPath(long, 240, 64)
      .split(' ')
      .filter((part) => /^[ML]/.test(part));
    expect(points.length).toBeLessThanOrEqual(240 + 1);
    expect(chartPath(long, 240, 64).endsWith('L240.0 0.0')).toBe(true);
  });

  it('places a corrupt arrival value (NaN, infinite) at the end, so the last step still equals the static area', () => {
    const odd = Float32Array.from([0, Number.NaN, Number.POSITIVE_INFINITY, -1]);
    const chance = Float32Array.from([1, 0.5, 0.25, 0]);
    const built = buildTimeline(chance, odd, 10, cellHa);
    expect(built.cumulative[9]).toBeCloseTo(1);
    expect(built.cumulative[10]).toBeCloseTo(1.75);
    expect(Number.isFinite(areaAt(built, 10))).toBe(true);
    const base = new Uint8ClampedArray(4 * 4).fill(255);
    const frame = new Uint8ClampedArray(base);
    applyFrame(base, odd, chance, 10, 9, frame);
    expect(Array.from(frame).filter((_, index) => index % 4 === 3)).toEqual([255, 0, 0, 0]);
  });

  it('refuses rasters of different sizes', () => {
    expect(() => buildTimeline(new Float32Array(2), new Float32Array(3), 5, cellHa)).toThrow();
  });
});

describe('formatMoment (ADR-0029, item 12)', () => {
  afterEach(async () => {
    await i18n.changeLanguage('en');
  });

  it('works the time out from the run\'s own step length, always with "≈"', async () => {
    await i18n.changeLanguage('en');
    // The calibrated 6 s step on a 30 m grid.
    expect(formatMoment(120, 600, 6)).toBe('step 120 of 600, ≈ 12 min');
    // An old run, served with the approximate 12 s grass scale.
    expect(formatMoment(120, 400, 12)).toBe('step 120 of 400, ≈ 24 min');
    expect(formatMoment(4, 400, 6)).toBe('step 4 of 400, ≈ < 1 min');
    expect(formatMoment(0, 400, 6)).toBe('step 0 of 400, ≈ < 1 min');
  });

  it('shows steps only when the run has no step length: nothing guesses a time', async () => {
    await i18n.changeLanguage('en');
    expect(formatMoment(120, 400, null)).toBe('step 120 of 400');
    expect(formatMoment(120, 400, null)).not.toMatch(/min|h\b|≈/);
  });

  it('shows hours and minutes from one hour up', async () => {
    await i18n.changeLanguage('en');
    expect(formatMoment(590, 7200, 6)).toBe('step 590 of 7,200, ≈ 59 min');
    expect(formatMoment(600, 7200, 6)).toBe('step 600 of 7,200, ≈ 1 h');
    expect(formatMoment(1250, 7200, 6)).toBe('step 1,250 of 7,200, ≈ 2 h 5 min');
    expect(formatMoment(7200, 7200, 6)).toBe('step 7,200 of 7,200, ≈ 12 h');
  });

  it('rounds a fractional step half up and works the time from the exact step', async () => {
    await i18n.changeLanguage('en');
    expect(formatMoment(2.5, 100, 12)).toBe('step 3 of 100, ≈ < 1 min');
    expect(formatMoment(5.4, 100, 12)).toBe('step 5 of 100, ≈ 1 min');
  });

  it('formats a duration in Bulgarian', async () => {
    await i18n.changeLanguage('bg');
    expect(formatMoment(1250, 7200, 6)).toBe('стъпка 1250 от 7200, ≈ 2 ч 5 мин');
    expect(formatDuration(45 * 60)).toBe('≈ 45 мин');
    expect(formatMoment(120, 400, null)).toBe('стъпка 120 от 400');
  });
});

describe('no fixed time scale (ADR-0029, item 12)', () => {
  it('no module of the app holds a step length of its own', () => {
    const root = resolve(__dirname, '..');
    const offenders: string[] = [];
    const walk = (directory: string): void => {
      for (const name of readdirSync(directory)) {
        const path = join(directory, name);
        if (statSync(path).isDirectory()) walk(path);
        else if (/\.(ts|tsx)$/.test(name) && !path.includes(join('src', 'test'))) {
          const text = readFileSync(path, 'utf8');
          if (/TIME_STEP_S|stepSeconds|approximate-grass/.test(text)) offenders.push(path);
        }
      }
    };
    walk(root);
    expect(offenders).toEqual([]);
  });
});
