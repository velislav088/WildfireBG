// SPDX-License-Identifier: GPL-3.0-or-later
// HTTP-level mock of the API (docs/api.md) for the end-to-end tests. It follows the in-app
// MockApi lifecycle (queued, running, succeeded) and serves the T-007 overlay fixture. Unlike
// MockApi it can also return the documented error responses.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import type { Page, Route } from '@playwright/test';
import type { Landscape, Point, RunRequest, RunTime, Stats, Worker } from '../src/api/types';

/**
 * The live cluster as a juror saw it on 3 December 2026 (T-094): the processor's median comes from
 * one tiny run, so it looks fastest; its device is null because it restarted after that run; and
 * the machines list 38 finished runs while the totals count 44, because 6 processor runs carry no
 * listed public name. GET /v1/workers and GET /v1/stats answered exactly this.
 */
export const jurorCluster: { workers: Worker[]; stats: Stats } = {
  workers: [
    {
      name: 'Homelab CPU',
      device: null,
      state: 'online',
      last_seen_at: '2026-12-03T19:12:02Z',
      heartbeat_age_s: 10,
      offline_since: null,
      completed_runs: 1,
      median_run_ms: 20,
    },
    {
      name: 'Homelab GTX 1660',
      device: 'cuda:NVIDIA GeForce GTX 1660',
      state: 'online',
      last_seen_at: '2026-12-03T19:11:59Z',
      heartbeat_age_s: 13,
      offline_since: null,
      completed_runs: 22,
      median_run_ms: 611,
    },
    {
      name: 'Laptop RTX 5050',
      device: 'cuda:NVIDIA GeForce RTX 5050 Laptop GPU',
      state: 'online',
      last_seen_at: '2026-12-03T19:12:00Z',
      heartbeat_age_s: 12,
      offline_since: null,
      completed_runs: 15,
      median_run_ms: 1465,
    },
  ],
  stats: {
    computed_runs: 44,
    members_simulated: 30310,
    queue_length: 0,
    devices: [
      { device: 'cpu', computed_runs: 7, members_simulated: 710, share: 7 / 44 },
      {
        device: 'cuda:NVIDIA GeForce GTX 1660',
        computed_runs: 22,
        members_simulated: 18800,
        share: 22 / 44,
      },
      {
        device: 'cuda:NVIDIA GeForce RTX 5050 Laptop GPU',
        computed_runs: 15,
        members_simulated: 10800,
        share: 15 / 44,
      },
    ],
  },
};

/** Answers GET /v1/workers and GET /v1/stats with `cluster`; register after `mockApi` to win. */
export async function mockCluster(
  page: Page,
  cluster: { workers: Worker[]; stats: Stats } = jurorCluster,
): Promise<void> {
  await page.route(
    (url) => url.pathname === '/v1/workers' || url.pathname === '/v1/stats',
    (route) =>
      json(
        route,
        200,
        new URL(route.request().url()).pathname === '/v1/workers'
          ? { items: cluster.workers }
          : cluster.stats,
      ),
  );
}

export const landscape: Landscape = {
  id: 'synthetic-01',
  name: 'synthetic-01',
  rows: 64,
  cols: 64,
  cell_size_m: 30,
  origin: { lat: 41.9766, lon: 24.586 },
  bounds: { south: 41.959352, west: 24.586, north: 41.9766, east: 24.6092 },
  time_step_s: 6,
};

/**
 * The time fields of a finished run (ADR-0029, items 10 and 11): a calibrated run, a run made
 * before ADR-0029 (served with the approximate 12 s grass scale), a run whose step length is not
 * valid (no time fields), and a calibrated run outside the calibrated domain.
 */
export type TimeCase = 'calibrated' | 'old' | 'none' | 'outside';
const TIME_FIELDS: Record<TimeCase, RunTime> = {
  calibrated: { time_step_s: 6, time_basis: 'calibrated-0.4', outside_calibrated_domain: false },
  // docs/api.md: an old run is served outside the calibrated domain, as schema 1 models are.
  old: { time_step_s: 12, time_basis: 'approximate-grass-12s', outside_calibrated_domain: true },
  none: {},
  outside: { time_step_s: 6, time_basis: 'calibrated-0.4', outside_calibrated_domain: true },
};

// A 1x1 transparent PNG for OpenStreetMap tiles, so the tests never depend on the tile server.
const tile = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=',
  'base64',
);
const overlay = readFileSync(
  fileURLToPath(new URL('../src/test/fixtures/burn_probability.tif', import.meta.url)),
);
const arrival = readFileSync(
  fileURLToPath(new URL('../src/test/fixtures/arrival_time.tif', import.meta.url)),
);

export interface MockOptions {
  /** Reject run submissions with this documented error code (HTTP 422). */
  submitError?: string;
  /** Serve a result without `arrival_time_url`, as an older engine would (ADR-0024). */
  noArrival?: boolean;
  /** The time fields of every finished run; calibrated by default. */
  time?: TimeCase;
  /** Serve `request` with this `max_steps` instead of what was sent, as for a run sent in steps
   *  (every run made before ADR-0029). */
  echoSteps?: number;
}

export interface MockApi {
  submitted: RunRequest[];
  /** States returned by GET /v1/runs/{id}, in order. */
  states: string[];
}

function json(route: Route, status: number, body: unknown): Promise<void> {
  return route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(body) });
}

function error(route: Route, status: number, code: string): Promise<void> {
  return json(route, status, { error: { code, message: 'Request failed', details: {} } });
}

export async function mockApi(page: Page, options: MockOptions = {}): Promise<MockApi> {
  const mock: MockApi = { submitted: [], states: [] };
  const runs = new Map<string, { request: RunRequest; polls: number }>();
  const time = TIME_FIELDS[options.time ?? 'calibrated'];

  await page.route(/^https:\/\/[a-c]\.tile\.openstreetmap\.org\//, (route) =>
    route.fulfill({ status: 200, contentType: 'image/png', body: tile }),
  );
  await page.route(
    (url) => url.pathname.startsWith('/v1/'),
    async (route) => {
      const request = route.request();
      const path = new URL(request.url()).pathname;
      const allRuns = [...runs.values()];
      const completed = allRuns.filter((run) => run.polls > 1);
      const busy = allRuns.some((run) => run.polls === 1);
      const members = completed.reduce((total, run) => total + run.request.ensemble_size, 0);
      if (request.method() === 'GET' && path === '/v1/workers') {
        return json(route, 200, {
          items: [
            {
              name: 'Demo CPU',
              device: completed.length ? 'cpu' : null,
              state: busy ? 'busy' : 'online',
              last_seen_at: new Date().toISOString(),
              heartbeat_age_s: 0,
              offline_since: null,
              completed_runs: completed.length,
              median_run_ms: completed.length ? 250 : null,
            },
          ],
        });
      }
      if (request.method() === 'GET' && path === '/v1/stats') {
        return json(route, 200, {
          computed_runs: completed.length,
          members_simulated: members,
          queue_length: allRuns.filter((run) => run.polls === 0).length,
          devices: completed.length
            ? [
                {
                  device: 'cpu',
                  computed_runs: completed.length,
                  members_simulated: members,
                  share: 1,
                },
              ]
            : [],
        });
      }
      if (request.method() === 'GET' && path === '/v1/landscapes') {
        return json(route, 200, { items: [landscape] });
      }
      if (request.method() === 'POST' && path === '/v1/runs') {
        const body = request.postDataJSON() as RunRequest;
        mock.submitted.push(body);
        if (options.submitError) return error(route, 422, options.submitError);
        const id = `run_e2e_${runs.size + 1}`;
        runs.set(id, { request: body, polls: 0 });
        return json(route, 202, {
          id,
          state: 'queued',
          seed: 42,
          links: { self: `/v1/runs/${id}` },
        });
      }
      const match =
        /^\/v1\/runs\/([^/]+)(\/result|\/burn_probability\.tif|\/arrival_time\.tif)?$/.exec(path);
      const run = match ? runs.get(match[1]) : undefined;
      if (!match || !run) return error(route, 404, 'run_not_found');
      const [, id, suffix] = match;
      if (!suffix) {
        run.polls += 1;
        const state = run.polls > 1 ? 'succeeded' : 'running';
        mock.states.push(state);
        const now = new Date().toISOString();
        const served: RunRequest = options.echoSteps
          ? { ...run.request, horizon_min: undefined, max_steps: options.echoSteps }
          : run.request;
        return json(route, 200, {
          id,
          state,
          seed: 42,
          request: served,
          created_at: now,
          started_at: now,
          finished_at: state === 'succeeded' ? now : null,
          error: null,
          worker: 'Demo CPU',
          ...(state === 'succeeded' ? { device: 'cpu', ...time } : {}),
          queue_wait_ms: 0,
          run_duration_ms: state === 'succeeded' ? 0 : null,
          total_duration_ms: state === 'succeeded' ? 0 : null,
        });
      }
      if (run.polls < 2) return error(route, 409, 'run_not_ready');
      if (suffix === '/result') {
        const origin: Point = landscape.origin;
        const { bounds } = landscape;
        return json(route, 200, {
          id,
          grid: { rows: landscape.rows, cols: landscape.cols, cell_size_m: 30, origin, bounds },
          burn_probability_url: `/v1/runs/${id}/burn_probability.tif`,
          manifest_url: `/v1/runs/${id}/manifest`,
          ...(options.noArrival ? {} : { arrival_time_url: `/v1/runs/${id}/arrival_time.tif` }),
          ...time,
        });
      }
      if (suffix === '/arrival_time.tif') {
        if (options.noArrival) return error(route, 404, 'run_not_found');
        return route.fulfill({ status: 200, contentType: 'image/tiff', body: arrival });
      }
      return route.fulfill({ status: 200, contentType: 'image/tiff', body: overlay });
    },
  );
  return mock;
}
