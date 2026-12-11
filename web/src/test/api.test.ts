// SPDX-License-Identifier: GPL-3.0-or-later
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError, HttpApi } from '../api/client';
import { createApi } from '../api/create';
import { MockApi } from '../api/mock';
import { pollRun } from '../api/poll';
import type { RunRequest } from '../api/types';

const request: RunRequest = {
  landscape_id: 'synthetic-01',
  ignition: { lat: 42.7, lon: 25.5 },
  wind: { speed_ms: 6, toward_deg: 225 },
  ensemble_size: 500,
  horizon_min: 60,
};

afterEach(() => {
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

describe('HTTP API', () => {
  it('submits the exact contract body and returns metadata', async () => {
    const fetcher = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          id: 'run_test',
          state: 'queued',
          seed: 42,
          links: { self: '/v1/runs/run_test' },
        }),
        { status: 202 },
      ),
    );
    vi.stubGlobal('fetch', fetcher);
    const result = await new HttpApi('http://localhost:8000/').submit(request);
    expect(result.id).toBe('run_test');
    const [url, options] = fetcher.mock.calls[0];
    expect(url).toBe('http://localhost:8000/v1/runs');
    expect(options.method).toBe('POST');
    expect(JSON.parse(options.body)).toEqual(request);
  });

  it('keeps stable error codes and handles non-JSON failures', async () => {
    vi.stubGlobal(
      'fetch',
      vi
        .fn()
        .mockResolvedValueOnce(
          new Response(
            JSON.stringify({
              error: { code: 'rate_limited', message: 'developer text', details: {} },
            }),
            { status: 429 },
          ),
        )
        .mockResolvedValueOnce(new Response('offline', { status: 503 })),
    );
    const api = new HttpApi('http://localhost:8000');
    await expect(api.submit(request)).rejects.toMatchObject({ code: 'rate_limited' });
    await expect(api.landscapes()).rejects.toBeInstanceOf(ApiError);
  });
});

describe('mock and polling', () => {
  it('keeps the mock landscape and result extent fixed when the ignition moves', async () => {
    const api = new MockApi();
    const [landscape] = await api.landscapes();
    expect(landscape.origin).toEqual({ lat: 42.75, lon: 25.45 });
    expect(landscape.bounds).toMatchObject({ north: 42.75, west: 25.45 });
    // Independent of the map helper: 64 cells of 30 m from the north-west corner.
    expect(landscape.bounds?.south).toBeCloseTo(42.7327524254402, 10);
    expect(landscape.bounds?.east).toBeCloseTo(25.4734877377967, 10);
    for (const ignition of [
      { lat: 42.74, lon: 25.46 },
      { lat: 42.738, lon: 25.465 },
    ]) {
      const submitted = await api.submit({ ...request, ignition });
      await api.run(submitted.id);
      await api.run(submitted.id);
      const { grid } = await api.result(submitted.id);
      expect(grid).toEqual({
        rows: 64,
        cols: 64,
        cell_size_m: 30,
        origin: { lat: 42.75, lon: 25.45 },
        bounds: landscape.bounds,
      });
    }
  });

  it('polls queued/running to success with backoff and stops at terminal state', async () => {
    vi.useFakeTimers();
    const api = new MockApi();
    const submitted = await api.submit(request);
    const states: string[] = [];
    const promise = pollRun(
      api,
      submitted.id,
      (run) => states.push(run.state),
      new AbortController().signal,
    );
    await vi.advanceTimersByTimeAsync(0);
    expect(states).toEqual(['running']);
    await vi.advanceTimersByTimeAsync(499);
    expect(states).toEqual(['running']);
    await vi.advanceTimersByTimeAsync(1);
    await promise;
    expect(states).toEqual(['running', 'succeeded']);
    await vi.advanceTimersByTimeAsync(10000);
    expect(states).toHaveLength(2);
    expect((await api.result(submitted.id)).burn_probability_url).toBeTruthy();
  });

  it('stops polling when aborted', async () => {
    vi.useFakeTimers();
    const api = new MockApi();
    const run = await api.submit(request);
    const controller = new AbortController();
    const update = vi.fn();
    const promise = pollRun(api, run.id, update, controller.signal);
    await vi.advanceTimersByTimeAsync(0);
    controller.abort();
    await promise;
    await vi.advanceTimersByTimeAsync(10000);
    expect(update).toHaveBeenCalledTimes(1);
  });

  it('doubles the polling delay and stops on a failed run', async () => {
    vi.useFakeTimers();
    class SlowApi extends MockApi {
      calls = 0;
      override async run(id: string) {
        const run = await super.run(id);
        return { ...run, state: ++this.calls < 4 ? ('running' as const) : ('failed' as const) };
      }
    }
    const api = new SlowApi();
    const submitted = await api.submit(request);
    const started = Date.now();
    const times: number[] = [];
    const promise = pollRun(
      api,
      submitted.id,
      () => times.push(Date.now() - started),
      new AbortController().signal,
    );
    await vi.advanceTimersByTimeAsync(3500);
    await promise;
    expect(times).toEqual([0, 500, 1500, 3500]);
    await vi.advanceTimersByTimeAsync(10000);
    expect(api.calls).toBe(4);
  });
});

describe('API adapter choice', () => {
  const origin = 'https://a.example:8443';

  it('uses the mock when the base is unset or blank', () => {
    expect(createApi(undefined, origin)).toBeInstanceOf(MockApi);
    expect(createApi('', origin)).toBeInstanceOf(MockApi);
    expect(createApi('   ', origin)).toBeInstanceOf(MockApi);
  });

  it('keeps an absolute address as given', () => {
    const api = createApi('http://localhost:8000', origin);
    expect(api).toBeInstanceOf(HttpApi);
    expect((api as HttpApi).base).toBe('http://localhost:8000');
  });

  it('resolves "/" to the origin the page was opened on', () => {
    expect((createApi('/', origin) as HttpApi).base).toBe('https://a.example:8443');
    expect((createApi('/', 'https://b.example') as HttpApi).base).toBe('https://b.example');
  });

  it('rejects values that could send requests elsewhere', () => {
    for (const bad of ['//evil.example', '//', '/api', 'evil.example', 'ftp://x.example']) {
      expect(() => createApi(bad, origin), bad).toThrow(/VITE_API_BASE_URL/);
    }
  });

  it('downloads rasters from the origin when the base was "/"', async () => {
    const fetcher = vi.fn().mockResolvedValue(new Response(new ArrayBuffer(4)));
    vi.stubGlobal('fetch', fetcher);
    const api = createApi('/', origin);
    await api.probability({ burn_probability_url: '/v1/runs/run_1/burn_probability.tif' } as never);
    expect(String(fetcher.mock.calls[0][0])).toBe(
      'https://a.example:8443/v1/runs/run_1/burn_probability.tif',
    );
  });
});
