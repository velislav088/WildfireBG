// SPDX-License-Identifier: GPL-3.0-or-later
import type { Api, Run } from './types';

export const isTerminal = (state: Run['state']): boolean =>
  ['succeeded', 'failed', 'expired'].includes(state);

function delay(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve) => {
    const finish = (): void => {
      clearTimeout(timer);
      signal.removeEventListener('abort', finish);
      resolve();
    };
    const timer = setTimeout(finish, ms);
    signal.addEventListener('abort', finish, { once: true });
    if (signal.aborted) finish();
  });
}

export async function pollRun(
  api: Api,
  id: string,
  update: (run: Run) => void,
  signal: AbortSignal,
): Promise<void> {
  let wait = 500;
  while (!signal.aborted) {
    const run = await api.run(id, signal);
    if (signal.aborted) return;
    update(run);
    if (isTerminal(run.state)) return;
    await delay(wait, signal);
    wait = Math.min(wait * 2, 5000);
  }
}
