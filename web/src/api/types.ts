// SPDX-License-Identifier: GPL-3.0-or-later
export interface Point {
  lat: number;
  lon: number;
}
/** Read-only WGS 84 envelope of a grid, in degrees (ADR-0016). */
export interface GeoBounds {
  south: number;
  west: number;
  north: number;
  east: number;
}
export interface Landscape {
  id: string;
  name: string;
  rows: number;
  cols: number;
  cell_size_m: number;
  /** North-west corner of the top-left cell (ADR-0014). */
  origin: Point;
  /** Display envelope from the API. Absent in older responses: the app then computes it. */
  bounds?: GeoBounds;
  /** Seconds one step of a run on this landscape stands for (ADR-0029, item 10). */
  time_step_s?: number;
}
/**
 * The time scale of a finished run (ADR-0029, items 10 and 11). All three are absent for a run
 * whose step length is not valid: the app then shows steps only.
 */
export interface RunTime {
  time_step_s?: number;
  /** For example `calibrated-0.4`; `approximate-…` for a run made before ADR-0029, whose
   *  step length the API sends as well. */
  time_basis?: string;
  outside_calibrated_domain?: boolean;
}
export interface RunRequest {
  landscape_id: string;
  ignition: Point;
  wind: { speed_ms: number; toward_deg: number };
  ensemble_size: number;
  /** Exactly one of `max_steps` and `horizon_min` (ADR-0029, item 10). The app sends `horizon_min`;
   *  `request` in GET /v1/runs/{id} holds what was sent. */
  max_steps?: number;
  /** Simulated minutes, 1 to 720. */
  horizon_min?: number;
  /** Optional deadlines in minutes for burn probability by horizon (ADR-0029, item 9). */
  horizons_min?: number[];
}
export type RunState = 'queued' | 'running' | 'succeeded' | 'failed' | 'expired';
export interface Submission {
  id: string;
  state: RunState;
  seed: number;
  links: { self: string };
}
export interface Run extends RunTime {
  id: string;
  state: RunState;
  seed: number;
  request: RunRequest;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  /** `cpu` or `cuda:<name>`; absent or null when the engine did not say (docs/api.md). */
  device?: string | null;
  /** The worker's public name, or null (docs/api.md). */
  worker?: string | null;
  error: { code: string; message: string; details: Record<string, unknown> } | null;
}
export interface Result extends RunTime {
  id: string;
  grid: { rows: number; cols: number; cell_size_m: number; origin: Point; bounds?: GeoBounds };
  burn_probability_url: string;
  manifest_url: string;
  /** Present only when the run stored an arrival-time raster (ADR-0024); absent, not null, otherwise. */
  arrival_time_url?: string;
  /** One entry per requested horizon; empty for a run without horizons (ADR-0029, item 9). */
  horizons?: { minutes: number; file: string; url: string }[];
}
/** One publicly named worker (GET /v1/workers, ADR-0025). Never carries hosts or addresses. */
export interface Worker {
  name: string;
  /** `cpu`, `cuda:<device name>`, or null until the worker has verified its device. */
  device: string | null;
  state: 'online' | 'busy' | 'offline';
  last_seen_at: string;
  heartbeat_age_s: number;
  offline_since: string | null;
  completed_runs: number;
  /** Median engine runtime in milliseconds; null before any run with a verified runtime. */
  median_run_ms: number | null;
}
export interface DeviceTotals {
  device: string | null;
  computed_runs: number;
  members_simulated: number;
  share: number;
}
/** Retained computation totals (GET /v1/stats, ADR-0025). */
export interface Stats {
  computed_runs: number;
  members_simulated: number;
  queue_length: number;
  devices: DeviceTotals[];
}
export interface Api {
  landscapes(signal?: AbortSignal): Promise<Landscape[]>;
  workers(signal?: AbortSignal): Promise<Worker[]>;
  stats(signal?: AbortSignal): Promise<Stats>;
  submit(request: RunRequest, signal?: AbortSignal): Promise<Submission>;
  run(id: string, signal?: AbortSignal): Promise<Run>;
  result(id: string, signal?: AbortSignal): Promise<Result>;
  probability(result: Result, signal?: AbortSignal): Promise<ArrayBuffer>;
  /** The arrival-time raster. Call only when `result.arrival_time_url` is present. */
  arrival(result: Result, signal?: AbortSignal): Promise<ArrayBuffer>;
}
