// SPDX-License-Identifier: GPL-3.0-or-later
// A run's time scale (ADR-0029, items 10 to 12): read from the API's fields, never assumed.
import { describe, expect, it } from 'vitest';
import { basisKind, outsideDomain, runSteps, timeScale } from '../map/moment';
import { DEFAULT_HORIZON_MIN, MAX_HORIZON_MIN, parseDuration, stepsFor } from '../map/duration';

describe('timeScale', () => {
  it('reads a calibrated run', () => {
    expect(
      timeScale({
        time_step_s: 6,
        time_basis: 'calibrated-0.4',
        outside_calibrated_domain: false,
      }),
    ).toEqual({ stepS: 6, basis: 'calibrated-0.4', outside: false });
  });

  it('reads an old run with the approximate grass scale', () => {
    expect(timeScale({ time_step_s: 12, time_basis: 'approximate-grass-12s' })).toEqual({
      stepS: 12,
      basis: 'approximate-grass-12s',
      outside: false,
    });
  });

  it('keeps the outside-domain flag', () => {
    expect(
      timeScale({ time_step_s: 6, time_basis: 'calibrated-0.4', outside_calibrated_domain: true })
        ?.outside,
    ).toBe(true);
  });

  it('gives no scale for a run without time fields, or with a step that is not valid', () => {
    expect(timeScale({})).toBeNull();
    expect(timeScale(null)).toBeNull();
    expect(timeScale(undefined)).toBeNull();
    for (const bad of [0, -6, Number.NaN, Number.POSITIVE_INFINITY, '6'])
      expect(timeScale({ time_step_s: bad as number, time_basis: 'calibrated-0.4' })).toBeNull();
  });

  it('reads each field on its own: a missing basis keeps the step and the flag', () => {
    // docs/api.md: a field the manifest has in an invalid form is left out, alone.
    expect(timeScale({ time_step_s: 6, outside_calibrated_domain: true })).toEqual({
      stepS: 6,
      basis: null,
      outside: true,
    });
    expect(timeScale({ time_step_s: 6, time_basis: '' })?.basis).toBeNull();
    expect(outsideDomain({ outside_calibrated_domain: true })).toBe(true);
    expect(outsideDomain({ time_step_s: 6 })).toBe(false);
    expect(outsideDomain(null)).toBe(false);
  });

  it('names the kind of basis', () => {
    expect(basisKind('calibrated-0.4')).toBe('calibrated');
    expect(basisKind('approximate-grass-12s')).toBe('approximate');
    expect(basisKind('something-else')).toBe('other');
    expect(basisKind(null)).toBe('other');
  });
});

describe('runSteps', () => {
  const scale = { stepS: 6, basis: 'calibrated-0.4', outside: false };

  it('takes max_steps when the request has it', () => {
    expect(runSteps({ max_steps: 400 }, null)).toBe(400);
    expect(runSteps({ max_steps: 400 }, scale)).toBe(400);
  });

  it("converts horizon_min with the run's own step, rounding up as the API does", () => {
    expect(runSteps({ horizon_min: 60 }, scale)).toBe(600);
    expect(runSteps({ horizon_min: 1 }, { ...scale, stepS: 7 })).toBe(9);
    expect(runSteps({ horizon_min: 720 }, scale)).toBe(7200);
  });

  it('gives no step count for horizon_min without a time scale', () => {
    expect(runSteps({ horizon_min: 60 }, null)).toBeNull();
    expect(runSteps({}, scale)).toBeNull();
  });
});

describe('the duration fields', () => {
  it('turns hours and minutes into whole minutes', () => {
    expect(parseDuration('1', '0')).toBe(60);
    expect(parseDuration('2', '30')).toBe(150);
    expect(parseDuration('', '45')).toBe(45);
    expect(parseDuration('3', '')).toBe(180);
  });

  it('refuses nothing, zero, fractions, negative values, 60 minutes and more than the cap', () => {
    expect(parseDuration('', '')).toBeNull();
    expect(parseDuration('0', '0')).toBeNull();
    expect(parseDuration('1.5', '0')).toBeNull();
    expect(parseDuration('-1', '0')).toBeNull();
    expect(parseDuration('1', '60')).toBeNull();
    expect(parseDuration('abc', '0')).toBeNull();
    expect(parseDuration(String(MAX_HORIZON_MIN / 60), '0')).toBe(MAX_HORIZON_MIN);
    expect(parseDuration(String(MAX_HORIZON_MIN / 60), '1')).toBeNull();
  });

  it('keeps the cap of ADR-0029 and a default inside it', () => {
    expect(MAX_HORIZON_MIN).toBeLessThanOrEqual(720);
    expect(DEFAULT_HORIZON_MIN).toBeGreaterThan(0);
    expect(DEFAULT_HORIZON_MIN).toBeLessThanOrEqual(MAX_HORIZON_MIN);
  });

  it("converts minutes to steps with a landscape's step", () => {
    expect(stepsFor(60, 6)).toBe(600);
    expect(stepsFor(60, 12)).toBe(300);
    expect(stepsFor(1, 7)).toBe(9);
  });
});
