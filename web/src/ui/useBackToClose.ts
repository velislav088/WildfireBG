// SPDX-License-Identifier: GPL-3.0-or-later
import { useEffect, useId, useRef } from 'react';

/**
 * While `open` is true, one history entry stands for the open surface, so the browser's back
 * button or back gesture (including Android's predictive back) closes it instead of leaving
 * the page. Closing it any other way removes that entry again.
 */
export function useBackToClose(open: boolean, close: () => void): void {
  const id = useId();
  const latest = useRef(close);
  latest.current = close;
  useEffect(() => {
    if (!open) return;
    const previous: unknown = history.state;
    history.pushState({ ...(typeof previous === 'object' ? previous : {}), overlay: id }, '');
    let popped = false;
    const onPop = (): void => {
      popped = true;
      latest.current();
    };
    window.addEventListener('popstate', onPop);
    return () => {
      window.removeEventListener('popstate', onPop);
      if (!popped && (history.state as { overlay?: string } | null)?.overlay === id) history.back();
    };
  }, [open, id]);
}
