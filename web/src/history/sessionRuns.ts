// SPDX-License-Identifier: GPL-3.0-or-later
// The runs of this browser session (T-037): what was computed, where and how long it took.
// Pure helpers plus one small hook. The list lives in sessionStorage inside try/catch, so a
// browser that refuses storage still gets a list for as long as the page stays open.
import { useCallback, useState } from 'react';
import type { Point, Run } from '../api/types';

export const HISTORY_SIZE = 5;
const KEY = 'wildfirebg.runs';

/** What is needed to show a run again, and to say when, where and how long it was computed. */
export interface HistoryEntry {
  id: string;
  landscape: string;
  point: Point;
  speed: number;
  direction: number;
  steps: number;
  startedAt: string | null;
  finishedAt: string | null;
  /** `cpu`, `cuda:<name>`, or null when the API did not say. */
  device: string | null;
  /** The worker's public name, or null. */
  worker: string | null;
  /** Wall time measured in this browser, used only when the API gave no start or finish time. */
  wallMs: number | null;
}

/** A run as the app holds it: always an id and a state, the rest once polled. */
export type RunView = Pick<Run, 'id' | 'state'> & Partial<Run>;

/** The entry for a finished run, or null when the run lacks its request. */
export function entryFromRun(run: RunView, wallMs: number | null): HistoryEntry | null {
  if (run.state !== 'succeeded' || !run.request) return null;
  const { request } = run;
  return {
    id: run.id,
    landscape: request.landscape_id,
    point: request.ignition,
    speed: request.wind.speed_ms,
    direction: request.wind.toward_deg,
    steps: request.max_steps,
    startedAt: run.started_at ?? null,
    finishedAt: run.finished_at ?? null,
    device: run.device ?? null,
    worker: run.worker ?? null,
    wallMs,
  };
}

/** The new run goes first; a run already listed keeps its place and its first record. */
export function addEntry(list: HistoryEntry[], entry: HistoryEntry): HistoryEntry[] {
  if (list.some((item) => item.id === entry.id)) return list;
  return [entry, ...list].slice(0, HISTORY_SIZE);
}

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

const isEntry = (value: unknown): value is HistoryEntry => {
  const item = value as Partial<HistoryEntry> | null;
  return (
    typeof item === 'object' &&
    item !== null &&
    typeof item.id === 'string' &&
    typeof item.landscape === 'string' &&
    typeof item.point?.lat === 'number' &&
    typeof item.point?.lon === 'number' &&
    typeof item.speed === 'number' &&
    typeof item.direction === 'number' &&
    typeof item.steps === 'number'
  );
};

function read(scope: string): HistoryEntry[] {
  try {
    const parsed: unknown = JSON.parse(window.sessionStorage.getItem(`${KEY}.${scope}`) ?? '[]');
    return Array.isArray(parsed) ? parsed.filter(isEntry).slice(0, HISTORY_SIZE) : [];
  } catch {
    return [];
  }
}

function write(scope: string, list: HistoryEntry[]): void {
  try {
    window.sessionStorage.setItem(`${KEY}.${scope}`, JSON.stringify(list));
  } catch {
    // Storage is full or refused: the list stays in memory.
  }
}

export function useRunHistory(scope: string): {
  entries: HistoryEntry[];
  record: (entry: HistoryEntry) => void;
} {
  const [entries, setEntries] = useState<HistoryEntry[]>(() => read(scope));
  const record = useCallback(
    (entry: HistoryEntry) => {
      setEntries((list) => {
        const next = addEntry(list, entry);
        if (next !== list) write(scope, next);
        return next;
      });
    },
    [scope],
  );
  return { entries, record };
}
