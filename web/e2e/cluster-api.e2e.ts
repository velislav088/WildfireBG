// SPDX-License-Identifier: GPL-3.0-or-later
import { expect, test } from '@playwright/test';
import { mockApi } from './mockApi';

test('cluster mock supports idle workers, queue totals and completed identity', async ({
  page,
}) => {
  await mockApi(page);
  await page.goto('/');
  const before = await page.evaluate(async () => ({
    workers: await (await fetch('/v1/workers')).json(),
    stats: await (await fetch('/v1/stats')).json(),
  }));
  expect(before.workers.items[0].name).toBe('Demo CPU');
  expect(before.workers.items[0].state).toBe('online');
  expect(before.stats.computed_runs).toBe(0);
  const result = await page.evaluate(async () => {
    const response = await fetch('/v1/runs', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({
        landscape_id: 'synthetic-01',
        ensemble_size: 10,
        max_steps: 20,
        ignition: { lat: 41.968, lon: 24.598 },
        wind: { speed_ms: 6, toward_deg: 225 },
      }),
    });
    const submitted = await response.json();
    const queued = await (await fetch('/v1/stats')).json();
    const running = await (await fetch(submitted.links.self)).json();
    const workers = await (await fetch('/v1/workers')).json();
    const finished = await (await fetch(submitted.links.self)).json();
    const stats = await (await fetch('/v1/stats')).json();
    return { queued, running, workers, finished, stats };
  });
  expect(result.queued.queue_length).toBe(1);
  expect(result.workers.items[0].state).toBe('busy');
  expect(result.running.worker).toBe('Demo CPU');
  expect(result.finished.worker).toBe('Demo CPU');
  expect(result.finished.total_duration_ms).toBeGreaterThanOrEqual(0);
  expect(result.finished).not.toHaveProperty('queue_position');
  expect(result.stats.computed_runs).toBe(1);
  expect(result.stats.members_simulated).toBe(10);
});
