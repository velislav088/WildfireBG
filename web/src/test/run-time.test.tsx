// SPDX-License-Identifier: GPL-3.0-or-later
// A result's times (ADR-0029, items 11 and 12): from the run's own step length, always with "≈"
// and a link to the calibration report; steps only without time fields; a caution outside the
// calibrated domain.
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import App from '../App';
import { MockApi } from '../api/mock';
import type { Result, Run, RunRequest, RunTime } from '../api/types';
import { CALIBRATION_REPORT } from '../map/moment';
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

const fixture = (name: string): ArrayBuffer =>
  Uint8Array.from(readFileSync(resolve('src/test/fixtures', name))).buffer;

/** A mock API whose finished runs carry the given time fields and, if set, a request in steps. */
class TimeApi extends MockApi {
  constructor(
    private readonly time: RunTime,
    private readonly echoSteps?: number,
  ) {
    super();
  }
  private strip<T extends RunTime>(value: T): T {
    const copy = { ...value };
    delete copy.time_step_s;
    delete copy.time_basis;
    delete copy.outside_calibrated_domain;
    return { ...copy, ...this.time };
  }
  async run(id: string): Promise<Run> {
    const run = await super.run(id);
    if (run.state !== 'succeeded') return run;
    const request: RunRequest = this.echoSteps
      ? { ...run.request, horizon_min: undefined, max_steps: this.echoSteps }
      : run.request;
    return { ...this.strip(run), request };
  }
  async result(id: string): Promise<Result> {
    return this.strip(await super.result(id));
  }
}

async function showResult(api: MockApi): Promise<void> {
  render(<App api={api} />);
  const run = i18n.t('controls.run');
  await screen.findByRole('button', { name: run });
  fireEvent.click(screen.getByText('test map click'));
  fireEvent.click(screen.getByRole('button', { name: run }));
  await waitFor(() => expect(screen.getByTestId('probability-layer')).toBeInTheDocument());
  // The time notes and the summary row load together, with the first result.
  await waitFor(() => expect(document.querySelector('.time-basis')).not.toBeNull());
}

const summary = (term: string): string | null => {
  const row = [...document.querySelectorAll('.summary div')].find(
    (item) => item.querySelector('dt')?.textContent === term,
  );
  return row?.querySelector('dd')?.textContent ?? null;
};

describe('the times of a result', () => {
  beforeEach(async () => {
    sessionStorage.clear();
    await i18n.changeLanguage('en');
    vi.spyOn(MockApi.prototype, 'probability').mockResolvedValue(fixture('burn_probability.tif'));
    vi.spyOn(MockApi.prototype, 'arrival').mockResolvedValue(fixture('arrival_time.tif'));
  });
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('a calibrated run: hours and minutes from its own step, with "≈" and the report link', async () => {
    await showResult(
      new TimeApi({
        time_step_s: 6,
        time_basis: 'calibrated-0.4',
        outside_calibrated_domain: false,
      }),
    );
    // One hour at 6 s per step: 600 steps.
    expect(summary('Simulated time')).toBe('≈ 1 h');
    expect(summary('Simulation steps')).toBe('600');
    const slider = await screen.findByRole('slider', { name: 'Moment in the run' });
    expect(slider).toHaveAttribute('max', '600');
    fireEvent.change(slider, { target: { value: '250' } });
    expect(document.querySelector('.time-moment')).toHaveTextContent('step 250 of 600, ≈ 25 min');
    expect(screen.getByText(/calibrated against published fire-spread models/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Calibration report' })).toHaveAttribute(
      'href',
      CALIBRATION_REPORT,
    );
    expect(screen.queryByText('Outside the calibrated range')).toBeNull();
  });

  it('an old run: the approximate 12 s grass scale it is served with, said in words', async () => {
    // docs/api.md: an old run is served outside the calibrated domain, as schema 1 models are.
    await showResult(
      new TimeApi(
        { time_step_s: 12, time_basis: 'approximate-grass-12s', outside_calibrated_domain: true },
        400,
      ),
    );
    expect(screen.getByRole('note', { name: 'Outside the calibrated range' })).toBeInTheDocument();
    expect(summary('Simulated time')).toBe('≈ 1 h 20 min');
    expect(summary('Simulation steps')).toBe('400');
    const slider = await screen.findByRole('slider', { name: 'Moment in the run' });
    fireEvent.change(slider, { target: { value: '120' } });
    expect(document.querySelector('.time-moment')).toHaveTextContent('step 120 of 400, ≈ 24 min');
    expect(screen.getByText(/made before the calibration/)).toHaveTextContent('12 s per step');
    expect(screen.getByRole('link', { name: 'Calibration report' })).toBeInTheDocument();
  });

  it('a run without time fields, sent in steps: steps only, nothing guesses a time', async () => {
    await showResult(new TimeApi({}, 400));
    expect(summary('Simulated time')).toBeNull();
    expect(summary('Simulation steps')).toBe('400');
    const slider = await screen.findByRole('slider', { name: 'Moment in the run' });
    fireEvent.change(slider, { target: { value: '120' } });
    expect(document.querySelector('.time-moment')).toHaveTextContent(/^step 120 of 400$/);
    expect(document.querySelector('.result')?.textContent).not.toMatch(/≈|\bmin\b/);
    expect(screen.getByText(/shown in steps only/)).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Calibration report' })).toBeNull();
  });

  it('a run without time fields, sent as horizon_min: the static map, no step count', async () => {
    await showResult(new TimeApi({}));
    expect(summary('Simulated time')).toBeNull();
    expect(summary('Simulation steps')).toBeNull();
    expect(screen.queryByRole('slider', { name: 'Moment in the run' })).toBeNull();
    expect(screen.getByText(/shown in steps only/)).toBeInTheDocument();
  });

  it('a run outside the calibrated domain: a visible caution with the range', async () => {
    await showResult(
      new TimeApi({
        time_step_s: 6,
        time_basis: 'calibrated-0.4',
        outside_calibrated_domain: true,
      }),
    );
    const note = screen.getByRole('note', { name: 'Outside the calibrated range' });
    expect(note).toBeVisible();
    expect(note).toHaveTextContent('2 to 12 m/s');
    expect(note).toHaveTextContent('20°');
    expect(note).toHaveTextContent('one very dry day');
    expect(summary('Simulated time')).toBe('≈ 1 h');
  });

  it('the demo API flags a calm run as outside the domain', async () => {
    render(<App api={new MockApi()} />);
    await screen.findByRole('button', { name: 'Run simulation' });
    fireEvent.change(screen.getByLabelText('Wind speed'), { target: { value: '1' } });
    fireEvent.click(screen.getByText('test map click'));
    fireEvent.click(screen.getByRole('button', { name: 'Run simulation' }));
    expect(
      await screen.findByRole('note', { name: 'Outside the calibrated range' }),
    ).toBeInTheDocument();
  });

  it('a run without a basis: the step and the caution stay, the basis is unknown', async () => {
    await showResult(new TimeApi({ time_step_s: 6, outside_calibrated_domain: true }));
    expect(summary('Simulated time')).toBe('≈ 1 h');
    expect(await screen.findByRole('slider', { name: 'Moment in the run' })).toHaveAttribute(
      'max',
      '600',
    );
    expect(screen.getByRole('note', { name: 'Outside the calibrated range' })).toBeInTheDocument();
    expect(screen.getByText(/basis of this step length is not known/)).toBeInTheDocument();
  });

  it('a run with only the flag: steps unknown, but the caution stays', async () => {
    await showResult(new TimeApi({ outside_calibrated_domain: true }, 400));
    expect(summary('Simulated time')).toBeNull();
    expect(screen.getByRole('note', { name: 'Outside the calibrated range' })).toBeInTheDocument();
  });

  it('says it in Bulgarian', async () => {
    await i18n.changeLanguage('bg');
    await showResult(
      new TimeApi({
        time_step_s: 6,
        time_basis: 'calibrated-0.4',
        outside_calibrated_domain: true,
      }),
    );
    expect(screen.getByRole('note', { name: 'Извън калибрирания обхват' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Доклад за калибрирането' })).toBeInTheDocument();
    expect(summary('Симулирано време')).toBe('≈ 1 ч');
  });
});
