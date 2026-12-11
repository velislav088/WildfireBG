// SPDX-License-Identifier: GPL-3.0-or-later
// The runs of this browser session (T-037): what was computed, where and how long it took.
// Pure helpers plus one small hook. The list lives in sessionStorage inside try/catch, so a
// browser that refuses storage still gets a list for as long as the page stays open.
import { useCallback, useEffect, useState } from 'react';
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
  /** `max_steps` as sent, or null for a run sent with `horizon_min` (ADR-0029). */
  steps: number | null;
  /** `horizon_min` as sent, or null for a run sent in steps. */
  minutes: number | null;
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
    steps: request.max_steps ?? null,
    minutes: request.horizon_min ?? null,
    startedAt: run.started_at ?? null,
    finishedAt: run.finished_at ?? null,
    device: run.device ?? null,
    worker: run.worker ?? null,
    wallMs,
  };
}

/** The new run goes first. A run already listed is replaced in place, so a reused id (the demo
 *  API starts again from run 1) never keeps another run's data; a measured wall time is kept. */
export function addEntry(list: HistoryEntry[], entry: HistoryEntry): HistoryEntry[] {
  const index = list.findIndex((item) => item.id === entry.id);
  if (index === -1) return [entry, ...list].slice(0, HISTORY_SIZE);
  const merged = { ...entry, wallMs: entry.wallMs ?? list[index].wallMs };
  if (JSON.stringify(merged) === JSON.stringify(list[index])) return list;
  return list.map((item, at) => (at === index ? merged : item));
}

function write(scope: string, list: HistoryEntry[]): void {
  try {
    window.sessionStorage.setItem(`${KEY}.${scope}`, JSON.stringify(list));
  } catch {
    // Storage is full or refused: the list stays in memory.
  }
}

function readRaw(scope: string): string | null {
  try {
    return window.sessionStorage.getItem(`${KEY}.${scope}`);
  } catch {
    return null;
  }
}

/** `persist` is false for the demo API: its runs end with the page, so its list must too.
 *  The stored list is checked and added once its reader has loaded (after the first screen). */
export function useRunHistory(
  scope: string,
  persist = true,
): {
  entries: HistoryEntry[];
  record: (entry: HistoryEntry) => void;
} {
  const [entries, setEntries] = useState<HistoryEntry[]>([]);
  const [stored] = useState(() => (persist ? readRaw(scope) : null));
  useEffect(() => {
    if (!stored) return;
    void import('./entries').then(({ parseStored }) =>
      // Runs finished since the page opened come first and win over a stored run of the same id.
      setEntries((list) =>
        [
          ...list,
          ...parseStored(stored).filter((old) => !list.some((now) => now.id === old.id)),
        ].slice(0, HISTORY_SIZE),
      ),
    );
  }, [stored]);
  const record = useCallback(
    (entry: HistoryEntry) => {
      setEntries((list) => {
        const next = addEntry(list, entry);
        if (next !== list && persist) write(scope, next);
        return next;
      });
    },
    [scope, persist],
  );
  return { entries, record };
}
