// SPDX-License-Identifier: GPL-3.0-or-later
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from '../App';
import { MockApi } from '../api/mock';
import type { Run } from '../api/types';
import { RunLine, RunList } from '../history/RunHistory';
import {
  addEntry,
  entryFromRun,
  formatMoment,
  HISTORY_SIZE,
  runDuration,
  type HistoryEntry,
} from '../history/sessionRuns';
import i18n from '../i18n';

vi.mock('../map/MapView', () => ({
  default: (props: {
    onSelect: (point: { lat: number; lon: number }) => void;
    raster: unknown;
  }) => (
    <div>
      <button onClick={() => props.onSelect({ lat: 42.74, lon: 25.46 })}>test map click</button>
      {props.raster ? <div data-testid="probability-layer" /> : null}
    </div>
  ),
}));

const ZONE = 'Europe/Sofia';
const entry = (over: Partial<HistoryEntry> = {}): HistoryEntry => ({
  id: 'run_1',
  landscape: 'synthetic-01',
  point: { lat: 42.74, lon: 25.46 },
  speed: 6,
  direction: 225,
  steps: 400,
  startedAt: '2026-12-02T10:14:59.600Z',
  finishedAt: '2026-12-02T10:15:00Z',
  device: 'cpu',
  worker: null,
  wallMs: null,
  ...over,
});
const flat = (text: string | null | undefined): string => (text ?? '').replace(/\s/g, ' ');

describe('run history helpers', () => {
  it('formats the finish time in a fixed zone, in English and Bulgarian', () => {
    expect(flat(formatMoment('2026-12-02T10:15:00Z', 'en', ZONE))).toBe('Dec 2, 2026, 12:15 PM');
    expect(flat(formatMoment('2026-12-02T10:15:00Z', 'bg', ZONE))).toBe('2.12.2026 г., 12:15');
    expect(formatMoment('not a date', 'en', ZONE)).toBeNull();
  });

  it('takes the duration from the API times, else from the browser', () => {
    expect(runDuration(entry())).toEqual({ ms: 400, measured: false });
    expect(runDuration(entry({ startedAt: null, wallMs: 1800 }))).toEqual({
      ms: 1800,
      measured: true,
    });
    expect(runDuration(entry({ finishedAt: null, wallMs: null }))).toBeNull();
  });

  it('keeps five runs, newest first, and lists a run once', () => {
    let list: HistoryEntry[] = [];
    for (let index = 1; index <= 7; index += 1) list = addEntry(list, entry({ id: `r${index}` }));
    expect(list.map((item) => item.id)).toEqual(['r7', 'r6', 'r5', 'r4', 'r3']);
    expect(list).toHaveLength(HISTORY_SIZE);
    expect(addEntry(list, entry({ id: 'r5' }))).toBe(list);
  });

  it('makes an entry only from a finished run with its request', () => {
    expect(entryFromRun({ id: 'a', state: 'running' }, null)).toBeNull();
    expect(entryFromRun({ id: 'a', state: 'succeeded' }, null)).toBeNull();
  });
});

describe('result line', () => {
  beforeEach(async () => {
    await i18n.changeLanguage('en');
  });
  const line = (item: HistoryEntry) =>
    render(<RunLine entry={item} timeZone={ZONE} />).container.querySelector('.run-line');

  it('says when, where and how long, and links to the cluster page', () => {
    const node = line(entry({ worker: 'Homelab', device: 'cuda:GTX 1660' }));
    expect(flat(node?.textContent ?? '')).toBe(
      'Computed on Dec 2, 2026, 12:15 PM on Homelab, GTX 1660 (graphics card) in 0.4 sec',
    );
    expect(node?.querySelector('a')).toHaveAttribute('href', '/cluster');
    expect(node?.querySelector('time')).toHaveAttribute('datetime', '2026-12-02T10:15:00Z');
  });

  it('names a processor and a graphics card differently', () => {
    const cpu = line(entry({ device: 'cpu' }))?.textContent;
    const gpu = line(entry({ device: 'cuda:RTX 5050' }))?.textContent;
    expect(cpu).toContain('processor (CPU)');
    expect(gpu).toContain('RTX 5050 (graphics card)');
    expect(cpu).not.toBe(gpu);
  });

  it('shows no device text when the run has no device and no worker', () => {
    const text = flat(line(entry({ device: null, worker: null }))?.textContent ?? '');
    expect(text).toBe('Computed on Dec 2, 2026, 12:15 PM in 0.4 sec');
    expect(text).not.toMatch(/CPU|graphics/);
  });

  it('labels a browser-measured duration as such', () => {
    const text = line(entry({ startedAt: null, wallMs: 2600 }))?.textContent;
    expect(text).toContain('in 2.6 sec (measured in this browser)');
  });

  it('is in Bulgarian when the language is Bulgarian', async () => {
    await act(async () => {
      await i18n.changeLanguage('bg');
    });
    const text = flat(line(entry({ worker: 'Homelab', device: 'cuda:GTX 1660' }))?.textContent);
    expect(text).toBe(
      'Изчислено на 2.12.2026 г., 12:15 на Homelab, GTX 1660 (видеокарта) за 0,4 сек',
    );
    await act(async () => {
      await i18n.changeLanguage('en');
    });
  });
});

describe('recent runs list', () => {
  it('opens a run on click and marks the current one', async () => {
    await i18n.changeLanguage('en');
    const onOpen = vi.fn();
    render(
      <RunList
        entries={[entry({ id: 'b', device: 'cuda:RTX 5050' }), entry({ id: 'a' })]}
        currentId="b"
        disabled={false}
        landscapeName={() => 'Synthetic hills'}
        onOpen={onOpen}
        timeZone={ZONE}
      />,
    );
    const items = screen.getAllByRole('button');
    expect(items[0]).toHaveAttribute('aria-current', 'true');
    fireEvent.click(items[0]);
    expect(onOpen).not.toHaveBeenCalled();
    fireEvent.click(items[1]);
    expect(onOpen).toHaveBeenCalledWith(expect.objectContaining({ id: 'a' }));
    expect(items[0]).toHaveTextContent('RTX 5050 (graphics card)');
  });
});

/** A mock API whose runs carry fixed times and devices, and which counts submissions. */
class TimedApi extends MockApi {
  submits = 0;
  runCalls: string[] = [];
  async submit(...args: Parameters<MockApi['submit']>) {
    this.submits += 1;
    return super.submit(...args);
  }
  async run(id: string): Promise<Run> {
    this.runCalls.push(id);
    const run = await super.run(id);
    if (run.state !== 'succeeded') return run;
    const order = Number(id.split('_').pop());
    return {
      ...run,
      started_at: `2026-12-02T10:${10 + order}:00Z`,
      finished_at: `2026-12-02T10:${10 + order}:00.400Z`,
      device: order === 1 ? 'cpu' : 'cuda:RTX 5050',
      worker: order === 1 ? null : 'Homelab',
    };
  }
}

describe('session history in the app', () => {
  beforeEach(async () => {
    sessionStorage.clear();
    await i18n.changeLanguage('en');
    vi.spyOn(MockApi.prototype, 'probability').mockImplementation(
      async () =>
        Uint8Array.from(readFileSync(resolve('src/test/fixtures/burn_probability.tif'))).buffer,
    );
  });

  async function runOnce(count: number) {
    await screen.findByRole('button', { name: 'Run simulation' });
    fireEvent.click(screen.getByText('test map click'));
    fireEvent.click(screen.getByRole('button', { name: 'Run simulation' }));
    await screen.findByText(new RegExp(`run_mock_${count}`));
    await waitFor(() => expect(screen.getByTestId('probability-layer')).toBeInTheDocument());
    await screen.findByText(/^Computed/);
  }

  it('shows a result line under a new result and lists it', async () => {
    const api = new TimedApi();
    render(<App api={api} />);
    await runOnce(1);
    expect(flat(document.querySelector('.run-line')?.textContent ?? '')).toContain(
      'on processor (CPU) in 0.4 sec',
    );
    expect(document.querySelector('.run-line time')).toHaveAttribute(
      'datetime',
      '2026-12-02T10:11:00.400Z',
    );
    expect(await screen.findByRole('heading', { name: 'Recent runs' })).toBeInTheDocument();
    expect(JSON.parse(sessionStorage.getItem('wildfirebg.runs.live') ?? '[]')).toHaveLength(1);
  });

  it('redraws an earlier run from the list without a new submission, with its own time', async () => {
    const api = new TimedApi();
    render(<App api={api} />);
    await runOnce(1);
    fireEvent.click(screen.getByRole('button', { name: 'Run simulation' }));
    await screen.findByText(/run_mock_2/);
    await waitFor(() =>
      expect(document.querySelector('.run-line time')).toHaveAttribute(
        'datetime',
        '2026-12-02T10:12:00.400Z',
      ),
    );
    expect(api.submits).toBe(2);
    expect(document.querySelector('.run-line')?.textContent).toContain(
      'Homelab, RTX 5050 (graphics card)',
    );

    const list = within(screen.getByRole('region', { name: 'Recent runs' }));
    expect(list.getAllByRole('button')).toHaveLength(2);
    fireEvent.click(list.getAllByRole('button')[1]);
    await screen.findByText(/run_mock_1/);
    await waitFor(() => expect(screen.getByTestId('probability-layer')).toBeInTheDocument());
    // No third submission: the run was opened, not computed again.
    expect(api.submits).toBe(2);
    expect(api.runCalls).toContain('run_mock_1');
    await waitFor(() =>
      expect(document.querySelector('.run-line time')).toHaveAttribute(
        'datetime',
        '2026-12-02T10:11:00.400Z',
      ),
    );
    expect(document.querySelector('.run-line')?.textContent).toContain('processor (CPU)');
    // The replaced result can be brought back with Undo.
    expect(
      await screen.findByText('The new run replaces the previous result.'),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Undo' }));
    await waitFor(() =>
      expect(document.querySelector('.run-line time')).toHaveAttribute(
        'datetime',
        '2026-12-02T10:12:00.400Z',
      ),
    );
    expect(api.submits).toBe(2);
  });

  it('keeps only the last five runs', async () => {
    const api = new TimedApi();
    render(<App api={api} />);
    await runOnce(1);
    for (let count = 2; count <= 6; count += 1) {
      await waitFor(() =>
        expect(screen.getByRole('button', { name: 'Run simulation' })).toBeEnabled(),
      );
      fireEvent.click(screen.getByRole('button', { name: 'Run simulation' }));
      await screen.findByText(new RegExp(`run_mock_${count}`));
      await waitFor(() =>
        expect(
          within(screen.getByRole('region', { name: 'Recent runs' })).getAllByRole('button')[0],
        ).toHaveAttribute('aria-current', 'true'),
      );
    }
    await waitFor(() =>
      expect(
        within(screen.getByRole('region', { name: 'Recent runs' })).getAllByRole('button'),
      ).toHaveLength(5),
    );
  });
});
