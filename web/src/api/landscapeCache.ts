// SPDX-License-Identifier: GPL-3.0-or-later
// Stale-while-revalidate for landscape metadata. The last list is shown at once on the next
// visit, and the API response replaces it when it arrives. Storage can be missing or blocked
// (private windows), so every access is guarded and a miss behaves like a first visit.
import type { Landscape } from './types';

const PREFIX = 'wildfirebg.landscapes.v1';
const MAX_AGE_MS = 7 * 24 * 60 * 60 * 1000;

interface Entry {
  at: number;
  items: Landscape[];
}

function valid(item: unknown): item is Landscape {
  if (typeof item !== 'object' || item === null) return false;
  const value = item as Partial<Landscape>;
  return (
    typeof value.id === 'string' &&
    typeof value.name === 'string' &&
    typeof value.rows === 'number' &&
    typeof value.cols === 'number' &&
    typeof value.cell_size_m === 'number' &&
    typeof value.origin?.lat === 'number' &&
    typeof value.origin?.lon === 'number'
  );
}

export function readLandscapes(scope: string, now = Date.now()): Landscape[] | null {
  try {
    const raw = localStorage.getItem(`${PREFIX}:${scope}`);
    if (!raw) return null;
    const entry = JSON.parse(raw) as Partial<Entry>;
    if (typeof entry.at !== 'number' || now - entry.at > MAX_AGE_MS) return null;
    if (!Array.isArray(entry.items) || !entry.items.every(valid)) return null;
    return entry.items.length ? entry.items : null;
  } catch {
    return null;
  }
}

export function writeLandscapes(scope: string, items: Landscape[], now = Date.now()): void {
  try {
    localStorage.setItem(`${PREFIX}:${scope}`, JSON.stringify({ at: now, items }));
  } catch {
    // Without storage the list is simply fetched every time.
  }
}
