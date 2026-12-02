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
}
export interface RunRequest {
  landscape_id: string;
  ignition: Point;
  wind: { speed_ms: number; toward_deg: number };
  ensemble_size: number;
  max_steps: number;
}
export type RunState = 'queued' | 'running' | 'succeeded' | 'failed' | 'expired';
export interface Submission {
  id: string;
  state: RunState;
  seed: number;
  links: { self: string };
}
export interface Run {
  id: string;
  state: RunState;
  seed: number;
  request: RunRequest;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  error: { code: string; message: string; details: Record<string, unknown> } | null;
}
export interface Result {
  id: string;
  grid: { rows: number; cols: number; cell_size_m: number; origin: Point; bounds?: GeoBounds };
  burn_probability_url: string;
  manifest_url: string;
  /** Present only when the run stored an arrival-time raster (ADR-0024); absent, not null, otherwise. */
  arrival_time_url?: string;
}
export interface Api {
  landscapes(signal?: AbortSignal): Promise<Landscape[]>;
  submit(request: RunRequest, signal?: AbortSignal): Promise<Submission>;
  run(id: string, signal?: AbortSignal): Promise<Run>;
  result(id: string, signal?: AbortSignal): Promise<Result>;
  probability(result: Result, signal?: AbortSignal): Promise<ArrayBuffer>;
  /** The arrival-time raster. Call only when `result.arrival_time_url` is present. */
  arrival(result: Result, signal?: AbortSignal): Promise<ArrayBuffer>;
}
