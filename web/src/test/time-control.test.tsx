// SPDX-License-Identifier: GPL-3.0-or-later
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fireEvent, render, screen } from '@testing-library/react';
import i18n from 'i18next';
import { beforeEach, describe, expect, it } from 'vitest';
import '../i18n';
import { decodeArrival, decodeProbability } from '../map/decoder';
import { createStepStore } from '../map/stepStore';
import TimeControl from '../map/TimeControl';
import { areaAt, buildTimeline } from '../map/timeline';

const grid = { rows: 64, cols: 64, cell_size_m: 30, origin: { lat: 42.7, lon: 25.5 } };
const read = (name: string): ArrayBuffer => {
  const bytes = readFileSync(resolve(__dirname, 'fixtures', name));
  return bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
};

describe('the fixture rasters of a run', () => {
  it('decode on the same grid, and the last step equals the static expected area', async () => {
    const probability = await decodeProbability(read('burn_probability.tif'), grid);
    const arrival = await decodeArrival(read('arrival_time.tif'), grid);
    expect(arrival.length).toBe(probability.values.length);
    // Ignition cell 0, no data -1 where nothing burned.
    expect(Math.min(...arrival)).toBe(-1);
    expect(arrival.filter((value) => value === 0).length).toBe(1);
    const timeline = buildTimeline(probability.values, arrival, 100, 0.09);
    const staticArea = probability.values.reduce((sum, value) => sum + value, 0) * 0.09;
    expect(areaAt(timeline, 100)).toBeCloseTo(staticArea, 3);
    // The fire grows: more area later than earlier, and it flattens before the end.
    expect(areaAt(timeline, 50)).toBeGreaterThan(areaAt(timeline, 10));
    expect(areaAt(timeline, 100)).toBeCloseTo(areaAt(timeline, 90), 3);
  });

  it('refuses an arrival raster on another grid', async () => {
    await expect(decodeArrival(read('arrival_time.tif'), { ...grid, rows: 32 })).rejects.toThrow();
  });
});

describe('the time control', () => {
  beforeEach(async () => {
    await i18n.changeLanguage('en');
  });

  /** A 40-step run; 12 s per step unless said otherwise (an old run's approximate scale). */
  function setup(stepS: number | null = 12) {
    const timeline = buildTimeline(
      Float32Array.from([1, 0.5, 0.5, 0]),
      Float32Array.from([0, 10, 20, -1]),
      40,
      0.09,
    );
    const store = createStepStore(40);
    render(<TimeControl timeline={timeline} store={store} stepS={stepS} />);
    return store;
  }

  it('starts at the end of the run, where the picture equals the static result', () => {
    setup();
    expect(screen.getByRole('slider', { name: 'Moment in the run' })).toHaveValue('40');
    expect(document.querySelector('.time-moment')).toHaveTextContent(/step 40 of 40/);
    expect(screen.getByText('0.2 ha')).toBeInTheDocument(); // 2 cells * 0.09 ha
    expect(screen.getByText(/typical arrival over many simulations/i)).toBeInTheDocument();
  });

  it('follows the slider: the moment, the area and the chart marker change', () => {
    const store = setup();
    const slider = screen.getByRole('slider', { name: 'Moment in the run' });
    fireEvent.change(slider, { target: { value: '10' } });
    expect(store.get()).toBe(10);
    expect(document.querySelector('.time-moment')).toHaveTextContent('step 10 of 40, ≈ 2 min');
    expect(screen.getByText('0.1 ha', { selector: 'dd' })).toBeInTheDocument(); // 1.5 cells
    const marker = document.querySelector('.time-chart-marker')!;
    expect(Number(marker.getAttribute('x1'))).toBeCloseTo(60);
  });

  it('describes the chart in words, with the values at the start, halfway and at the end', () => {
    setup();
    const chart = screen.getByRole('img', { name: /Burned area over the run/ });
    expect(chart).toHaveAccessibleName(
      'Burned area over the run: 0.1 ha at the start, 0.2 ha halfway, 0.2 ha at the end.',
    );
  });

  it('offers play, then pause, and plays again from the end', () => {
    const store = setup();
    // Nothing has played yet, so the button says Play although the slider starts at the end.
    expect(screen.getByRole('button', { name: 'Play' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Play' }));
    expect(store.get()).toBe(0);
    expect(screen.getByRole('button', { name: 'Pause' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Pause' }));
    expect(screen.getByRole('button', { name: 'Play' })).toBeInTheDocument();
    // Once it has played, the end of the run offers to play it again.
    fireEvent.change(screen.getByRole('slider'), { target: { value: '40' } });
    expect(screen.getByRole('button', { name: 'Play again' })).toBeInTheDocument();
  });

  it('shows the moment as plain text: the throttled region is the only live one', () => {
    setup();
    const moment = document.querySelector('.time-moment')!;
    expect(moment.tagName).toBe('P');
    expect(moment.closest('[aria-live]')).toBeNull();
    const live = document.querySelectorAll('.time-control [aria-live], .time-control output');
    expect(live).toHaveLength(1);
  });

  it("works the time out from the run's own step length", () => {
    setup(6);
    fireEvent.change(screen.getByRole('slider'), { target: { value: '20' } });
    expect(document.querySelector('.time-moment')).toHaveTextContent('step 20 of 40, ≈ 2 min');
  });

  it('shows steps only for a run without a step length', () => {
    setup(null);
    fireEvent.change(screen.getByRole('slider'), { target: { value: '20' } });
    expect(document.querySelector('.time-moment')).toHaveTextContent(/^step 20 of 40$/);
    expect(screen.getByRole('slider')).toHaveAttribute('aria-valuetext', 'step 20 of 40');
  });
});
