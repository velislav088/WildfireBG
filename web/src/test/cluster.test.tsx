// SPDX-License-Identifier: GPL-3.0-or-later
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { act, render, screen, within } from '@testing-library/react';
import type { Api, Stats, Worker } from '../api/types';
import Cluster from '../cluster/Cluster';
import { REFRESH_MS, REQUEST_TIMEOUT_MS } from '../cluster/useCluster';
import i18n from '../i18n';

function worker(overrides: Partial<Worker>): Worker {
  return {
    name: 'homelab',
    device: 'cuda:NVIDIA GeForce RTX 5050',
    state: 'busy',
    last_seen_at: '2026-12-01T10:00:00Z',
    heartbeat_age_s: 3,
    offline_since: null,
    completed_runs: 1234,
    median_run_ms: 2600,
    ...overrides,
  };
}

const GPU = worker({});
const CPU = worker({
  name: 'laptop',
  device: 'cpu',
  state: 'online',
  completed_runs: 12,
  median_run_ms: 41000,
});
const STATS: Stats = {
  computed_runs: 1234567,
  members_simulated: 98765432,
  queue_length: 4321,
  devices: [],
};

type Mock = ReturnType<typeof vi.fn>;

interface Fake {
  api: Api;
  workers: Mock;
  stats: Mock;
}

function fake(workers: Mock): Fake {
  const stats = vi.fn(() => Promise.resolve(STATS));
  return { api: { workers, stats } as unknown as Api, workers, stats };
}

function ok(list: Worker[] = [GPU, CPU]): Fake {
  return fake(vi.fn(() => Promise.resolve(list)));
}

function setHidden(hidden: boolean): void {
  Object.defineProperty(document, 'hidden', { configurable: true, get: () => hidden });
  document.dispatchEvent(new Event('visibilitychange'));
}

async function tick(ms: number): Promise<void> {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
  });
}

beforeEach(() => {
  vi.useFakeTimers();
});

afterEach(async () => {
  vi.useRealTimers();
  Reflect.deleteProperty(document, 'hidden');
  await act(async () => {
    await i18n.changeLanguage('en');
  });
});

it('shows both machines with state, device, finished runs and median time', async () => {
  render(<Cluster api={ok().api} />);
  await tick(0);
  const cards = screen.getAllByTestId('worker');
  expect(cards).toHaveLength(2);
  const [gpu, cpu] = cards;
  expect(within(gpu).getByRole('heading', { name: 'homelab' })).toBeInTheDocument();
  expect(gpu).toHaveAttribute('data-state', 'busy');
  expect(gpu).toHaveTextContent('Computing');
  expect(gpu).toHaveTextContent('Graphics card: NVIDIA GeForce RTX 5050');
  expect(gpu).toHaveTextContent('1,234');
  expect(gpu).toHaveTextContent(/2\.6\s*sec/);
  expect(within(cpu).getByRole('heading', { name: 'laptop' })).toBeInTheDocument();
  expect(cpu).toHaveTextContent('Idle');
  expect(cpu).toHaveTextContent('Processor (CPU)');
  expect(cpu).toHaveTextContent(/41\s*sec/);
  expect(screen.getByTestId('compare-verdict')).toHaveTextContent('16 times faster');
});

it('formats the totals for the language', async () => {
  render(<Cluster api={ok().api} />);
  await tick(0);
  expect(screen.getByTestId('total-runs')).toHaveTextContent('1,234,567');
  expect(screen.getByTestId('total-members')).toHaveTextContent('98,765,432');
  expect(screen.getByTestId('queue-length')).toHaveTextContent('4,321');
  await act(async () => {
    await i18n.changeLanguage('bg');
  });
  const bg = (value: number): string => new Intl.NumberFormat('bg').format(value);
  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Клъстерът');
  expect(screen.getByTestId('total-runs').textContent).toBe(bg(STATS.computed_runs));
  expect(screen.getByTestId('total-members').textContent).toBe(bg(STATS.members_simulated));
  expect(screen.getByTestId('queue-length').textContent).toBe(bg(STATS.queue_length));
});

it('says so when no machine has reported in', async () => {
  render(<Cluster api={ok([]).api} />);
  await tick(0);
  expect(screen.getByTestId('cluster-empty')).toBeInTheDocument();
  expect(screen.queryAllByTestId('worker')).toHaveLength(0);
  expect(screen.getByTestId('compare-verdict')).toHaveTextContent('appears once');
});

it('shows an alert with a retry button when the first request fails', async () => {
  const workers = vi.fn().mockRejectedValueOnce(new Error('down')).mockResolvedValue([GPU, CPU]);
  render(<Cluster api={fake(workers).api} />);
  expect(screen.getByText('Loading the cluster…')).toBeInTheDocument();
  await tick(0);
  expect(screen.getByRole('alert')).toHaveTextContent('The cluster data is not available');
  expect(screen.queryAllByTestId('worker')).toHaveLength(0);
  expect(workers).toHaveBeenCalledTimes(1);
  await act(async () => {
    screen.getByRole('button', { name: 'Try now' }).click();
    await vi.advanceTimersByTimeAsync(0);
  });
  expect(workers).toHaveBeenCalledTimes(2);
  expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  expect(screen.getAllByTestId('worker')).toHaveLength(2);
});

it('shows the failure in Bulgarian', async () => {
  render(<Cluster api={fake(vi.fn(() => Promise.reject(new Error('down')))).api} />);
  await tick(0);
  await act(async () => {
    await i18n.changeLanguage('bg');
  });
  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Клъстерът');
  expect(screen.getByRole('alert')).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: 'Try now' })).not.toBeInTheDocument();
});

it('keeps the data and shows the stale note when a later request fails', async () => {
  const workers = vi.fn().mockResolvedValueOnce([GPU, CPU]).mockRejectedValue(new Error('down'));
  render(<Cluster api={fake(workers).api} />);
  await tick(0);
  expect(screen.getAllByTestId('worker')).toHaveLength(2);
  await tick(REFRESH_MS);
  expect(workers).toHaveBeenCalledTimes(2);
  expect(screen.getAllByTestId('worker')).toHaveLength(2);
  expect(screen.getByTestId('total-runs')).toHaveTextContent('1,234,567');
  expect(screen.getByText(/The last update failed\. Showing the data from/)).toBeInTheDocument();
  expect(screen.queryByRole('alert')).not.toBeInTheDocument();
});

it('asks again after the refresh interval', async () => {
  const { api, workers, stats } = ok();
  render(<Cluster api={api} />);
  await tick(0);
  expect(workers).toHaveBeenCalledTimes(1);
  await tick(REFRESH_MS - 1);
  expect(workers).toHaveBeenCalledTimes(1);
  await tick(1);
  expect(workers).toHaveBeenCalledTimes(2);
  expect(stats).toHaveBeenCalledTimes(2);
  await tick(REFRESH_MS);
  expect(workers).toHaveBeenCalledTimes(3);
});

it('does not ask while the tab is hidden and asks at once when it is visible again', async () => {
  const { api, workers } = ok();
  render(<Cluster api={api} />);
  await tick(0);
  expect(workers).toHaveBeenCalledTimes(1);
  act(() => setHidden(true));
  await tick(REFRESH_MS * 4);
  expect(workers).toHaveBeenCalledTimes(1);
  act(() => setHidden(false));
  await tick(0);
  expect(workers).toHaveBeenCalledTimes(2);
  await tick(REFRESH_MS);
  expect(workers).toHaveBeenCalledTimes(3);
});

it('aborts the request in flight when the page is left', () => {
  const signals: AbortSignal[] = [];
  const workers = vi.fn((signal?: AbortSignal) => {
    signals.push(signal as AbortSignal);
    return new Promise<Worker[]>(() => {});
  });
  const view = render(<Cluster api={fake(workers).api} />);
  expect(signals).toHaveLength(1);
  expect(signals[0].aborted).toBe(false);
  view.unmount();
  expect(signals[0].aborted).toBe(true);
});

it('announces a state change but not the first answer', async () => {
  const workers = vi
    .fn()
    .mockResolvedValueOnce([GPU, CPU])
    .mockResolvedValue([GPU, { ...CPU, state: 'offline' as const }]);
  render(<Cluster api={fake(workers).api} />);
  await tick(0);
  const live = screen
    .getAllByRole('status')
    .find((element) => element.classList.contains('visually-hidden')) as HTMLElement;
  expect(live).toBeEmptyDOMElement();
  await tick(REFRESH_MS);
  expect(live).toHaveTextContent('laptop: Offline.');
  expect(live).not.toHaveTextContent('homelab');
});

it('treats a request that never answers as a failure and keeps polling', async () => {
  const workers = vi
    .fn()
    .mockReturnValueOnce(new Promise(() => undefined))
    .mockResolvedValue([GPU, CPU]);
  render(<Cluster api={fake(workers).api} />);
  await tick(REQUEST_TIMEOUT_MS - 1);
  expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  await tick(1);
  expect(screen.getByRole('alert')).toHaveTextContent('The cluster data is not available');
  await tick(REFRESH_MS);
  expect(workers).toHaveBeenCalledTimes(2);
  expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  expect(screen.getAllByTestId('worker')).toHaveLength(2);
});

it('draws bars without NaN when every median is zero', async () => {
  const zero = [worker({ name: 'a', median_run_ms: 0 }), worker({ name: 'b', median_run_ms: 0 })];
  render(<Cluster api={ok(zero).api} />);
  await tick(0);
  const bars = screen.getByTestId('compare').querySelectorAll<HTMLElement>('.cluster-bar-fill');
  expect(bars).toHaveLength(2);
  bars.forEach((bar) => expect(bar.style.width).toBe('2%'));
});
