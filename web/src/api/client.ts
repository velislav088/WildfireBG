// SPDX-License-Identifier: GPL-3.0-or-later
import type { Api, Landscape, Result, Run, RunRequest, Submission } from './types';

export class ApiError extends Error {
  constructor(public readonly code: string) {
    super(code);
  }
}

/**
 * Turns the build-time `VITE_API_BASE_URL` into an absolute base.
 * An absolute URL is used as given. A value that starts with "/" (for example "/") means
 * "this site's own origin", so one build serves every address the site is opened on and a
 * proxy in front of it can rewrite `/v1/*`. Raster downloads need the absolute form.
 */
export function resolveApiBase(raw: string, origin: string): string {
  const value = raw.trim();
  const absolute = value.startsWith('/') ? new URL(value, origin).toString() : value;
  return absolute.replace(/\/$/, '');
}

export class HttpApi implements Api {
  readonly base: string;
  constructor(base: string) {
    this.base = base.replace(/\/$/, '');
  }

  private async json<T>(path: string, options: RequestInit = {}): Promise<T> {
    let response: Response;
    try {
      response = await fetch(this.base + path, options);
    } catch (error) {
      if (options.signal?.aborted) throw error;
      throw new ApiError('service_unavailable');
    }
    if (!response.ok) {
      const body: unknown = await response.json().catch(() => null);
      const code =
        typeof body === 'object' &&
        body !== null &&
        'error' in body &&
        typeof body.error === 'object' &&
        body.error !== null &&
        'code' in body.error &&
        typeof body.error.code === 'string'
          ? body.error.code
          : 'service_unavailable';
      throw new ApiError(code);
    }
    return response.json() as Promise<T>;
  }

  async landscapes(signal?: AbortSignal): Promise<Landscape[]> {
    return (await this.json<{ items: Landscape[] }>('/v1/landscapes', { signal })).items;
  }
  submit(request: RunRequest, signal?: AbortSignal): Promise<Submission> {
    return this.json('/v1/runs', {
      method: 'POST',
      signal,
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(request),
    });
  }
  run(id: string, signal?: AbortSignal): Promise<Run> {
    return this.json(`/v1/runs/${encodeURIComponent(id)}`, { signal });
  }
  result(id: string, signal?: AbortSignal): Promise<Result> {
    return this.json(`/v1/runs/${encodeURIComponent(id)}/result`, { signal });
  }

  probability(result: Result, signal?: AbortSignal): Promise<ArrayBuffer> {
    return this.raster(result.burn_probability_url, signal);
  }
  arrival(result: Result, signal?: AbortSignal): Promise<ArrayBuffer> {
    if (!result.arrival_time_url) throw new ApiError('engine_error');
    return this.raster(result.arrival_time_url, signal);
  }

  private async raster(path: string, signal?: AbortSignal): Promise<ArrayBuffer> {
    try {
      const response = await fetch(new URL(path, this.base + '/'), { signal });
      if (!response.ok) throw new ApiError('engine_error');
      return await response.arrayBuffer();
    } catch (error) {
      if (signal?.aborted) throw error;
      throw new ApiError('engine_error');
    }
  }
}
