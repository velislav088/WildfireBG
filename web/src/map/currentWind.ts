// SPDX-License-Identifier: GPL-3.0-or-later
// The current wind at a point, from Open-Meteo (source D4, CC BY 4.0). The only code that calls
// the service, so a test can replace `fetch` and the rest of the app never touches the network.
import type { Point } from '../api/types';

export const OPEN_METEO_URL = 'https://api.open-meteo.com/v1/forecast';
/** The app's wind limits (docs/api.md): speed 0 to 30 m/s. */
export const MAX_SPEED_MS = 30;

export interface CurrentWind {
  /** Metres per second, one decimal, 0 to 30. */
  speedMs: number;
  /** Degrees clockwise from north that the wind blows TOWARD, a whole number from 0 to 359. */
  towardDeg: number;
  /** True when the service reported a speed above the limit and it was set to the limit. */
  clamped: boolean;
}

export type CurrentWindFailure = 'unreachable' | 'bad_response' | 'out_of_range';

export class CurrentWindError extends Error {
  constructor(readonly code: CurrentWindFailure) {
    super(code);
    this.name = 'CurrentWindError';
  }
}

/**
 * Open-Meteo gives the direction the wind comes FROM; the API of this project takes the direction
 * it blows TOWARD. They differ by half a turn: a wind from the west (270) blows toward the east (90).
 */
export function towardFromFrom(fromDeg: number): number {
  return (((fromDeg + 180) % 360) + 360) % 360;
}

export function currentWindUrl(point: Point): string {
  const query = new URLSearchParams({
    latitude: String(point.lat),
    longitude: String(point.lon),
    current: 'wind_speed_10m,wind_direction_10m',
    wind_speed_unit: 'ms',
  });
  return `${OPEN_METEO_URL}?${query.toString()}`;
}

/** Reads the service's answer. A speed over the limit is clamped; anything else odd is rejected. */
export function parseCurrentWind(body: unknown): CurrentWind {
  const current =
    typeof body === 'object' && body !== null
      ? (body as { current?: Record<string, unknown> }).current
      : undefined;
  const speed = current?.wind_speed_10m;
  const from = current?.wind_direction_10m;
  if (typeof speed !== 'number' || typeof from !== 'number') {
    throw new CurrentWindError('bad_response');
  }
  if (!Number.isFinite(speed) || !Number.isFinite(from) || speed < 0 || from < 0 || from > 360) {
    throw new CurrentWindError('out_of_range');
  }
  return {
    speedMs: Math.round(Math.min(speed, MAX_SPEED_MS) * 10) / 10,
    towardDeg: Math.round(towardFromFrom(from)) % 360,
    clamped: speed > MAX_SPEED_MS,
  };
}

/** Asks Open-Meteo for the current wind at a point. Nothing is stored. */
export async function fetchCurrentWind(
  point: Point,
  signal?: AbortSignal,
  fetcher: typeof fetch = (...args) => fetch(...args),
): Promise<CurrentWind> {
  let response: Response;
  try {
    response = await fetcher(currentWindUrl(point), { signal });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new CurrentWindError('unreachable');
  }
  if (!response.ok) throw new CurrentWindError('unreachable');
  let body: unknown;
  try {
    body = await response.json();
  } catch {
    if (signal?.aborted) throw new DOMException('Aborted', 'AbortError');
    throw new CurrentWindError('bad_response');
  }
  return parseCurrentWind(body);
}
