// SPDX-License-Identifier: GPL-3.0-or-later

/**
 * The moment shown by the time control, outside React state. Playback changes it every frame; the
 * canvas listens and paints directly, and only the small readouts re-render, so the rest of the
 * app does not render sixty times a second.
 */
export interface StepStore {
  get(): number;
  set(step: number): void;
  subscribe(listener: () => void): () => void;
}

export function createStepStore(initial = 0): StepStore {
  let value = initial;
  const listeners = new Set<() => void>();
  return {
    get: () => value,
    set(step) {
      if (step === value) return;
      value = step;
      listeners.forEach((listener) => listener());
    },
    subscribe(listener) {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
  };
}
