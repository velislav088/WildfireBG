// SPDX-License-Identifier: GPL-3.0-or-later
// Reads the public cluster data (GET /v1/workers and GET /v1/stats) and keeps it fresh. It asks
// again every few seconds, stops asking while the tab is hidden, and asks at once when the tab
// comes back. The API caches each answer for at most five seconds, so asking more often gains
// nothing. A failed refresh keeps the last data on screen and is reported beside it.
import { useCallback, useEffect, useState } from 'react';
import type { Api, Stats, Worker } from '../api/types';

export const REFRESH_MS = 5000;
/** A refresh that has not answered by then counts as failed, so one stalled request cannot stop the polling. */
export const REQUEST_TIMEOUT_MS = 10000;

export interface ClusterData {
  /** False until the first answer or the first failure. */
  settled: boolean;
  workers: Worker[] | null;
  stats: Stats | null;
  /** True when the latest refresh failed. Earlier data, if any, is still in `workers` and `stats`. */
  failed: boolean;
  /** When the data on screen arrived (milliseconds since the epoch). */
  updatedAt: number | null;
  /** Ask now, for the "Try now" button. */
  refresh: () => void;
}

export function useCluster(api: Api, intervalMs: number = REFRESH_MS): ClusterData {
  const [data, setData] = useState<Omit<ClusterData, 'refresh'>>({
    settled: false,
    workers: null,
    stats: null,
    failed: false,
    updatedAt: null,
  });
  const [attempt, setAttempt] = useState(0);
  const refresh = useCallback(() => setAttempt((n) => n + 1), []);

  useEffect(() => {
    let stopped = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let controller: AbortController | undefined;

    const schedule = (): void => {
      clearTimeout(timer);
      if (!stopped && !document.hidden) timer = setTimeout(() => void load(), intervalMs);
    };
    const load = async (): Promise<void> => {
      clearTimeout(timer);
      controller?.abort();
      const own = new AbortController();
      controller = own;
      let timedOut = false;
      const deadline = setTimeout(() => {
        timedOut = true;
        own.abort();
      }, REQUEST_TIMEOUT_MS);
      try {
        // Racing the abort makes the deadline work even for a request that ignores its signal.
        const aborted = new Promise<never>((_, reject) =>
          own.signal.addEventListener('abort', () => reject(new Error('aborted'))),
        );
        const [workers, stats] = await Promise.race([
          Promise.all([api.workers(own.signal), api.stats(own.signal)]),
          aborted,
        ]);
        if (stopped || own.signal.aborted) return;
        setData({ settled: true, workers, stats, failed: false, updatedAt: Date.now() });
      } catch {
        // Aborted by the page being left, by the tab hiding or by a newer refresh: say nothing.
        if (stopped || (own.signal.aborted && !timedOut)) return;
        setData((previous) => ({ ...previous, settled: true, failed: true }));
      } finally {
        clearTimeout(deadline);
      }
      schedule();
    };
    const onVisibility = (): void => {
      if (document.hidden) {
        clearTimeout(timer);
        controller?.abort();
      } else {
        void load();
      }
    };

    document.addEventListener('visibilitychange', onVisibility);
    void load();
    return () => {
      stopped = true;
      clearTimeout(timer);
      controller?.abort();
      document.removeEventListener('visibilitychange', onVisibility);
    };
  }, [api, intervalMs, attempt]);

  return { ...data, refresh };
}
