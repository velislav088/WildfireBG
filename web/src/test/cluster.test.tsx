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
  // The 41 s and 2.6 s medians are not ranked against each other (T-094).
  expect(screen.getByTestId('compare-verdict')).not.toHaveTextContent('16');
  expect(screen.getByTestId('compare-verdict')).toHaveTextContent(
    'Measured with the same simulation on both',
  );
  expect(screen.getByTestId('compare-verdict')).toHaveTextContent('with the earlier model 0.3');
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
  expect(screen.queryByTestId('compare')).not.toBeInTheDocument();
  expect(screen.getByTestId('compare-verdict')).toHaveTextContent('9.8 to 13.4 times faster');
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

// The live cluster as a juror saw it on 3 December 2026 (web/e2e/mockApi.ts, jurorCluster).
const JUROR_WORKERS = [
  worker({
    name: 'Homelab CPU',
    device: null,
    state: 'online',
    completed_runs: 1,
    median_run_ms: 20,
  }),
  worker({
    name: 'Homelab GTX 1660',
    device: 'cuda:NVIDIA GeForce GTX 1660',
    state: 'online',
    completed_runs: 22,
    median_run_ms: 611,
  }),
  worker({
    name: 'Laptop RTX 5050',
    device: 'cuda:NVIDIA GeForce RTX 5050 Laptop GPU',
    state: 'online',
    completed_runs: 15,
    median_run_ms: 1465,
  }),
];
const JUROR_STATS: Stats = {
  computed_runs: 44,
  members_simulated: 30310,
  queue_length: 0,
  devices: [],
};

function juror(): Api {
  return {
    workers: vi.fn(() => Promise.resolve(JUROR_WORKERS)),
    stats: vi.fn(() => Promise.resolve(JUROR_STATS)),
  } as unknown as Api;
}

it('never ranks machines by medians of runs of different sizes', async () => {
  render(<Cluster api={juror()} />);
  await tick(0);
  const compare = screen.getByTestId('compare');
  expect(compare.querySelectorAll('.cluster-bar-fill')).toHaveLength(0);
  const rows = within(compare).getAllByTestId('compare-row');
  expect(rows).toHaveLength(3);
  rows.forEach((row) => expect(row).toHaveTextContent('Not enough comparable simulations yet'));
  // The 20 ms of a single tiny processor run is not presented as the fastest machine.
  expect(compare).not.toHaveTextContent('20 ms');
  const verdict = screen.getByTestId('compare-verdict');
  expect(verdict).toHaveTextContent('RTX 5050 laptop GPU the engine ran 9.8 to 13.4 times faster');
  expect(verdict).not.toHaveTextContent('appears once');
});

it('says when a device will be known instead of calling it unverified', async () => {
  render(<Cluster api={juror()} />);
  await tick(0);
  const [cpu, gtx] = screen.getAllByTestId('worker');
  expect(cpu).toHaveTextContent('Shown once a finished simulation reports its device');
  expect(cpu).not.toHaveTextContent('Processor (CPU)');
  expect(gtx).toHaveTextContent('Graphics card: NVIDIA GeForce GTX 1660');
});

it('reconciles the total with the machine cards', async () => {
  render(<Cluster api={juror()} />);
  await tick(0);
  expect(screen.getByTestId('total-runs')).toHaveTextContent('44');
  expect(screen.getByTestId('runs-split')).toHaveTextContent(
    'By the machines below: 38. Not on their cards: 6 (for example',
  );
  await act(async () => {
    await i18n.changeLanguage('bg');
  });
  expect(screen.getByTestId('runs-split')).toHaveTextContent('От машините по-долу: 38.');
  expect(screen.getByTestId('runs-split')).toHaveTextContent('Извън картите им: 6 (например');
});

// The two answers are cached separately (api service), so a run that finished between them makes
// the total one higher. The text must not claim a cause: it only gives examples.
it('words a difference of one run from cache timing neutrally', async () => {
  const stats = vi.fn(() => Promise.resolve({ ...JUROR_STATS, computed_runs: 39 }));
  const api = { workers: vi.fn(() => Promise.resolve(JUROR_WORKERS)), stats } as unknown as Api;
  render(<Cluster api={api} />);
  await tick(0);
  const split = screen.getByTestId('runs-split');
  expect(split).toHaveTextContent('By the machines below: 38. Not on their cards: 1 (for example');
  expect(split).toHaveTextContent('or finished since the cards were refreshed');
  expect(split).not.toHaveTextContent('renamed');
});

it('shows no split when the machine cards add up to the total', async () => {
  const stats = vi.fn(() => Promise.resolve({ ...JUROR_STATS, computed_runs: 38 }));
  const api = { workers: vi.fn(() => Promise.resolve(JUROR_WORKERS)), stats } as unknown as Api;
  render(<Cluster api={api} />);
  await tick(0);
  expect(screen.getByTestId('total-runs')).toHaveTextContent('38');
  expect(screen.queryByTestId('runs-split')).not.toBeInTheDocument();
});

it('links to the home page and the reading pages under its header', () => {
  render(<Cluster api={ok().api} />);
  const pages = screen.getByRole('navigation', { name: 'Pages' });
  expect(within(pages).getByRole('link', { name: 'Home page' })).toHaveAttribute('href', '/');
  const links = within(pages)
    .getAllByRole('link')
    .map((link) => link.getAttribute('href'));
  expect(links).toEqual(['/', '/guide', '/how-it-works', '/method', '/map']);
});
