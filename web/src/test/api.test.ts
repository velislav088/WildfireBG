// SPDX-License-Identifier: GPL-3.0-or-later
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError, HttpApi } from '../api/client';
import { MockApi } from '../api/mock';
import { pollRun } from '../api/poll';
import type { RunRequest } from '../api/types';

const request: RunRequest = {
  landscape_id: 'synthetic-01',
  ignition: { lat: 42.7, lon: 25.5 },
  wind: { speed_ms: 6, toward_deg: 225 },
  ensemble_size: 500,
  max_steps: 400,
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
