// SPDX-License-Identifier: GPL-3.0-or-later
import { describe, expect, it, vi } from 'vitest';
import {
  CurrentWindError,
  currentWindUrl,
  fetchCurrentWind,
  parseCurrentWind,
  towardFromFrom,
} from '../map/currentWind';

const point = { lat: 42.74, lon: 25.46 };
const answer = (speed: unknown, from: unknown, ok = true): typeof fetch =>
  vi.fn(async () => ({
    ok,
    json: async () => ({ current: { wind_speed_10m: speed, wind_direction_10m: from } }),
  })) as unknown as typeof fetch;
const reading = (speed: number, from: number) => ({
  current: { wind_speed_10m: speed, wind_direction_10m: from },
});

describe('from to toward', () => {
  it.each([
    [0, 180],
    [90, 270],
    [180, 0],
    [270, 90],
    [350, 170],
    [360, 180],
    [225, 45],
  ])('a wind from %i degrees blows toward %i degrees', (from, toward) => {
    expect(towardFromFrom(from)).toBe(toward);
  });
  it('is its own inverse', () => {
    for (const degrees of [0, 33, 179, 271]) {
      expect(towardFromFrom(towardFromFrom(degrees))).toBeCloseTo(degrees);
    }
  });
});

describe('current wind request', () => {
  it('asks the Open-Meteo forecast API for the current wind in m/s', () => {
    const url = new URL(currentWindUrl(point));
    expect(url.origin + url.pathname).toBe('https://api.open-meteo.com/v1/forecast');
    expect(url.searchParams.get('latitude')).toBe('42.74');
    expect(url.searchParams.get('longitude')).toBe('25.46');
    expect(url.searchParams.get('current')).toBe('wind_speed_10m,wind_direction_10m');
    expect(url.searchParams.get('wind_speed_unit')).toBe('ms');
  });

  it('converts a wind from the west into a wind toward the east', async () => {
    const fetcher = answer(4.26, 270);
    await expect(fetchCurrentWind(point, undefined, fetcher)).resolves.toEqual({
      speedMs: 4.3,
      towardDeg: 90,
      clamped: false,
    });
    expect(fetcher).toHaveBeenCalledWith(currentWindUrl(point), { signal: undefined });
  });

  it('keeps a whole-number direction inside 0 to 359', () => {
    expect(parseCurrentWind(reading(1, 180)).towardDeg).toBe(0);
    expect(parseCurrentWind(reading(1, 179.6)).towardDeg).toBe(0);
  });

  it('clamps a speed above 30 m/s and says so', async () => {
    await expect(fetchCurrentWind(point, undefined, answer(41, 0))).resolves.toEqual({
      speedMs: 30,
      towardDeg: 180,
      clamped: true,
    });
  });

  it.each([
    ['a negative speed', -1, 10],
    ['a direction above 360', 3, 361],
    ['a negative direction', 3, -5],
    ['a speed that is not finite', Infinity, 10],
  ])('rejects %s', async (_name, speed, from) => {
    await expect(fetchCurrentWind(point, undefined, answer(speed, from))).rejects.toMatchObject({
      code: 'out_of_range',
    });
  });

  it('rejects an answer without numbers', async () => {
    await expect(fetchCurrentWind(point, undefined, answer('4', null))).rejects.toMatchObject({
      code: 'bad_response',
    });
    const empty = vi.fn(async () => ({
      ok: true,
      json: async () => ({}),
    })) as unknown as typeof fetch;
    await expect(fetchCurrentWind(point, undefined, empty)).rejects.toBeInstanceOf(
      CurrentWindError,
    );
  });

  it('reports a network error, an error status and bad JSON', async () => {
    const down = vi.fn(async () => {
      throw new TypeError('Failed to fetch');
    }) as unknown as typeof fetch;
    await expect(fetchCurrentWind(point, undefined, down)).rejects.toMatchObject({
      code: 'unreachable',
    });
    await expect(fetchCurrentWind(point, undefined, answer(1, 1, false))).rejects.toMatchObject({
      code: 'unreachable',
    });
    const garbled = vi.fn(async () => ({
      ok: true,
      json: async () => {
        throw new SyntaxError('Unexpected token');
      },
    })) as unknown as typeof fetch;
    await expect(fetchCurrentWind(point, undefined, garbled)).rejects.toMatchObject({
      code: 'bad_response',
    });
  });

  it('rethrows an abort as it is', async () => {
    const controller = new AbortController();
    const aborting = vi.fn(async () => {
      controller.abort();
      throw new DOMException('Aborted', 'AbortError');
    }) as unknown as typeof fetch;
    await expect(fetchCurrentWind(point, controller.signal, aborting)).rejects.toMatchObject({
      name: 'AbortError',
    });
  });
});
