// SPDX-License-Identifier: GPL-3.0-or-later
import { flushSync } from 'react-dom';

export function prefersReducedMotion(): boolean {
  return window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;
}

type Transitioning = Document & { startViewTransition?: (update: () => void) => unknown };

/**
 * Runs a state change inside a view transition where the browser supports it, so panel
 * states cross-fade. Under reduced motion, or without support, the change is applied at once.
 */
export function withViewTransition(update: () => void): void {
  const doc = document as Transitioning;
  if (!doc.startViewTransition || prefersReducedMotion()) {
    update();
    return;
  }
  doc.startViewTransition(() => flushSync(update));
}
