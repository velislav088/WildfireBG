// SPDX-License-Identifier: GPL-3.0-or-later
import { ApiError } from './client';
import type { Api, Landscape, Result, Run, RunRequest, Submission } from './types';
import fixtureUrl from '../test/fixtures/burn_probability.tif?url';

export class MockApi implements Api {
  private runs = new Map<string, { run: Run; polls: number }>();

  async landscapes(): Promise<Landscape[]> {
    return [
      {
        id: 'synthetic-01',
        name: 'Synthetic hills',
        rows: 64,
        cols: 64,
        cell_size_m: 30,
        origin: { lat: 42.75, lon: 25.45 },
      },
    ];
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
    entry.run = {
      ...entry.run,
      state: entry.polls > 1 ? 'succeeded' : 'running',
      started_at: entry.run.created_at,
      finished_at: entry.polls > 1 ? new Date().toISOString() : null,
    };
    return entry.run;
  }
  async result(id: string): Promise<Result> {
    const entry = this.runs.get(id);
    if (!entry) throw new ApiError('run_not_found');
    if (entry.run.state !== 'succeeded') throw new ApiError('run_not_ready');
    return {
      id,
      grid: {
        rows: 64,
        cols: 64,
        cell_size_m: 30,
        origin: { lat: entry.run.request.ignition.lat, lon: entry.run.request.ignition.lon },
      },
      burn_probability_url: '/mock/burn_probability.tif',
      manifest_url: '/mock/manifest',
    };
  }

  async probability(_result: Result, signal?: AbortSignal): Promise<ArrayBuffer> {
    const response = await fetch(fixtureUrl, { signal });
    if (!response.ok) throw new ApiError('engine_error');
    return response.arrayBuffer();
  }
}
