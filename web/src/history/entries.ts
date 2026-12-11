// SPDX-License-Identifier: GPL-3.0-or-later
// Reading and showing the entries of the session list (T-037). Loaded after the first screen:
// the map's first-screen budget (npm run check:budget) does not pay for it.
import type { HistoryEntry } from './sessionRuns';

/** How long a run took: from the API's times, else the browser's own measurement. */
export function runDuration(entry: HistoryEntry): { ms: number; measured: boolean } | null {
  if (entry.startedAt && entry.finishedAt) {
    const ms = Date.parse(entry.finishedAt) - Date.parse(entry.startedAt);
    if (Number.isFinite(ms) && ms >= 0) return { ms, measured: false };
  }
  return entry.wallMs !== null && entry.wallMs >= 0 ? { ms: entry.wallMs, measured: true } : null;
}

/** A date and time in the browser's time zone (or `timeZone`) and the page's language. */
export function formatMoment(iso: string, language: string, timeZone?: string): string | null {
  const epoch = Date.parse(iso);
  if (!Number.isFinite(epoch)) return null;
  return new Intl.DateTimeFormat(language, {
    dateStyle: 'medium',
    timeStyle: 'short',
    timeZone,
  }).format(epoch);
}

const kind = (value: unknown, type: 'string' | 'number'): boolean =>
  typeof value === type && (type === 'string' ? value !== '' : Number.isFinite(value));
// Text that may be absent: undefined and null both mean null; anything else must be a string.
const orNull = (value: unknown): string | null | undefined =>
  value == null ? null : typeof value === 'string' ? value : undefined;

/** A stored entry checked field by field, or null. Never throws: storage is not trusted. */
export function parseEntry(value: unknown): HistoryEntry | null {
  const item = value as Record<string, unknown> | null;
  const point = item?.point as Record<string, unknown> | null | undefined;
  const [startedAt, finishedAt, device, worker] = [
    item?.startedAt,
    item?.finishedAt,
    item?.device,
    item?.worker,
  ].map(orNull);
  const wallMs = item?.wallMs ?? null;
  // Entries stored before ADR-0029 have steps and no minutes.
  const steps = item?.steps ?? null;
  const minutes = item?.minutes ?? null;
  if (
    typeof item !== 'object' ||
    item === null ||
    !kind(item.id, 'string') ||
    !kind(item.landscape, 'string') ||
    !kind(point?.lat, 'number') ||
    !kind(point?.lon, 'number') ||
    !kind(item.speed, 'number') ||
    !kind(item.direction, 'number') ||
    (steps !== null && !kind(steps, 'number')) ||
    (minutes !== null && !kind(minutes, 'number')) ||
    (steps === null && minutes === null) ||
    [startedAt, finishedAt, device, worker].includes(undefined) ||
    (wallMs !== null && !kind(wallMs, 'number'))
  )
    return null;
  const { id, landscape, speed, direction } = item;
  return {
    ...{ id, landscape, speed, direction, steps, minutes, wallMs },
    point: { lat: point?.lat as number, lon: point?.lon as number },
    ...{ startedAt, finishedAt, device, worker },
  } as HistoryEntry;
}

/** The entries of a stored list, each checked; a broken list gives none. */
export function parseStored(raw: string): HistoryEntry[] {
  try {
    const parsed: unknown = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.flatMap((item) => parseEntry(item) ?? []) : [];
  } catch {
    return [];
  }
}
