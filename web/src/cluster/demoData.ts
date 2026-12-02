// SPDX-License-Identifier: GPL-3.0-or-later
// Sample cluster data for the in-app demo, which runs without an API (src/api/mock.ts). It is a
// separate module so that the first screen of the map and of the home page does not carry it.
import type { Stats, Worker } from '../api/types';

export function demoWorkers(): Worker[] {
  const now = new Date().toISOString();
  return [
    {
      name: 'Demo CPU',
      device: 'cpu',
      state: 'online',
      last_seen_at: now,
      heartbeat_age_s: 3,
      offline_since: null,
      completed_runs: 12,
      median_run_ms: 41000,
    },
    {
      name: 'Demo GPU',
      device: 'cuda:Demo GPU',
      state: 'busy',
      last_seen_at: now,
      heartbeat_age_s: 2,
      offline_since: null,
      completed_runs: 31,
      median_run_ms: 2600,
    },
  ];
}

export function demoStats(): Stats {
  return {
    computed_runs: 43,
    members_simulated: 21500,
    queue_length: 1,
    devices: [
      { device: 'cpu', computed_runs: 12, members_simulated: 6000, share: 12 / 43 },
      { device: 'cuda:Demo GPU', computed_runs: 31, members_simulated: 15500, share: 31 / 43 },
    ],
  };
}
