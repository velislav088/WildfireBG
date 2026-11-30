// SPDX-License-Identifier: GPL-3.0-or-later
import { HttpApi } from './client';
import { MockApi } from './mock';
import type { Api } from './types';

/**
 * Chooses the API adapter from the build-time `VITE_API_BASE_URL`.
 *
 * - unset or blank: the in-memory mock (demo mode);
 * - an absolute http(s) address: the HTTP adapter on that address;
 * - exactly "/": the HTTP adapter on the origin the page was opened on, so one build works on
 *   every address the site is served from and a proxy in front can rewrite `/v1/*`. The raster
 *   client needs an absolute base, so the origin is spelled out.
 *
 * Anything else (for example "//host" or "/api") is a configuration mistake and fails loudly
 * instead of sending requests somewhere unintended.
 */
export function createApi(raw: string | undefined, origin: string): Api {
  const value = raw?.trim();
  if (!value) return new MockApi();
  if (value === '/') return new HttpApi(new URL(origin).origin);
  if (/^https?:\/\/[^/]/i.test(value)) return new HttpApi(value);
  throw new Error('VITE_API_BASE_URL must be an absolute http(s) address or "/"');
}
