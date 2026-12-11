// SPDX-License-Identifier: GPL-3.0-or-later
import { ApiError } from './client';
import type { Api, Landscape, Result, Run, RunRequest, Stats, Submission, Worker } from './types';
import fixtureUrl from '../test/fixtures/burn_probability.tif?url';
import arrivalUrl from '../test/fixtures/arrival_time.tif?url';

// The fixture's fixed north-west grid corner (ADR-0014), independent of the ignition.
const origin = { lat: 42.75, lon: 25.45 };
const sizeMetres = 64 * 30;
const grid: Result['grid'] = {
  rows: 64,
  cols: 64,
  cell_size_m: 30,
  origin,
  bounds: {
    south: origin.lat - sizeMetres / 111320,
    west: origin.lon,
    north: origin.lat,
    east: origin.lon + sizeMetres / (111320 * Math.cos((origin.lat * Math.PI) / 180)),
  },
};

// The demo's time scale: the calibrated step of a 30 m grid (ADR-0029, item 1).
const STEP_S = 6;
const BASIS = 'calibrated-0.4';
/** The calibrated domain's wind, as the API flags it (ADR-0029, item 4). */
const outside = (request: RunRequest): boolean =>
  request.wind.speed_ms < 2 || request.wind.speed_ms > 12;

export class MockApi implements Api {
  private runs = new Map<string, { run: Run; polls: number }>();

  async landscapes(): Promise<Landscape[]> {
    return [
      {
        id: 'synthetic-01',
        name: 'Synthetic hills',
        ...grid,
        time_step_s: STEP_S,
      },
    ];
  }
  // Sample cluster for the in-app demo (no API). Loaded on demand: the map never needs it.
  async workers(): Promise<Worker[]> {
    return (await import('../cluster/demoData')).demoWorkers();
  }
  async stats(): Promise<Stats> {
    return (await import('../cluster/demoData')).demoStats();
  }
  async submit(request: RunRequest): Promise<Submission> {
    const id = `run_mock_${this.runs.size + 1}`;
    this.runs.set(id, {
      polls: 0,
      run: {
        id,
        request,
        state: 'queued',
        seed: 42,
        created_at: new Date().toISOString(),
        started_at: null,
        finished_at: null,
        error: null,
      },
    });
    return { id, state: 'queued', seed: 42, links: { self: `/v1/runs/${id}` } };
  }
  async run(id: string): Promise<Run> {
    const entry = this.runs.get(id);
    if (!entry) throw new ApiError('run_not_found');
    entry.polls += 1;
    const done = entry.polls > 1;
    entry.run = {
      ...entry.run,
      state: done ? 'succeeded' : 'running',
      started_at: entry.run.created_at,
      finished_at: done ? new Date().toISOString() : null,
      ...(done
        ? {
            time_step_s: STEP_S,
            time_basis: BASIS,
            outside_calibrated_domain: outside(entry.run.request),
          }
        : {}),
    };
    return entry.run;
  }
  async result(id: string): Promise<Result> {
    const entry = this.runs.get(id);
    if (!entry) throw new ApiError('run_not_found');
    if (entry.run.state !== 'succeeded') throw new ApiError('run_not_ready');
    return {
      id,
      grid: { ...grid },
      burn_probability_url: '/mock/burn_probability.tif',
      manifest_url: '/mock/manifest',
      arrival_time_url: '/mock/arrival_time.tif',
      time_step_s: STEP_S,
      time_basis: BASIS,
      outside_calibrated_domain: outside(entry.run.request),
    };
  }

  async probability(_result: Result, signal?: AbortSignal): Promise<ArrayBuffer> {
    const response = await fetch(fixtureUrl, { signal });
    if (!response.ok) throw new ApiError('engine_error');
    return response.arrayBuffer();
  }

  async arrival(_result: Result, signal?: AbortSignal): Promise<ArrayBuffer> {
    const response = await fetch(arrivalUrl, { signal });
    if (!response.ok) throw new ApiError('engine_error');
    return response.arrayBuffer();
  }
}
