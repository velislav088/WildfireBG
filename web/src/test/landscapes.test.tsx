// SPDX-License-Identifier: GPL-3.0-or-later
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import App from '../App';
import { ApiError } from '../api/client';
import { MockApi } from '../api/mock';
import type { Landscape } from '../api/types';
import { gridBounds } from '../map/bounds';
import '../i18n';

vi.mock('../map/MapView', () => ({
  default: (props: {
    view: unknown;
    point: unknown;
    onSelect: (point: { lat: number; lon: number }) => void;
  }) => {
    return (
      <div>
        <p data-testid="view">{JSON.stringify(props.view)}</p>
        <p data-testid="point">{JSON.stringify(props.point)}</p>
        <button onClick={() => props.onSelect({ lat: 41.8, lon: 23.15 })}>test map click</button>
      </div>
    );
  },
}));

const synthetic: Landscape = {
  id: 'synthetic-01',
  name: 'synthetic-01',
  rows: 512,
  cols: 512,
  cell_size_m: 30,
  origin: { lat: 41.98, lon: 24.6 },
};
const kresna: Landscape = {
  id: 'kresna',
  name: 'Kresna Gorge',
  rows: 512,
  cols: 512,
  cell_size_m: 30,
  origin: { lat: 41.871, lon: 23.055 },
};

function api(): MockApi {
  const value = new MockApi();
  vi.spyOn(value, 'landscapes').mockResolvedValue([synthetic, kresna]);
  return value;
}

describe('landscape selector', () => {
  it('lists every landscape and centres the map on the first one', async () => {
    render(<App api={api()} />);
    const select = await screen.findByLabelText('Landscape');
    await waitFor(() => expect(select).toHaveValue('synthetic-01'));
    expect(screen.getByRole('option', { name: 'Kresna Gorge' })).toBeInTheDocument();
    expect(JSON.parse(screen.getByTestId('view').textContent ?? 'null')).toEqual(
      gridBounds(synthetic),
    );
  });

  it('recentres on the chosen tile from its north-west origin and clears the ignition', async () => {
    const submit = vi.spyOn(MockApi.prototype, 'submit');
    render(<App api={api()} />);
    const select = await screen.findByLabelText('Landscape');
    await waitFor(() => expect(select).toHaveValue('synthetic-01'));
    fireEvent.click(screen.getByText('test map click'));
    expect(screen.getByTestId('point')).not.toHaveTextContent('null');

    fireEvent.change(select, { target: { value: 'kresna' } });

    const view = JSON.parse(screen.getByTestId('view').textContent ?? 'null');
    expect(view).toEqual(gridBounds(kresna));
    // North-west corner is the top-left of the view; 512 cells of 30 m is 15.36 km.
    expect(view[1][0]).toBeCloseTo(41.871, 6);
    expect(view[0][1]).toBeCloseTo(23.055, 6);
    expect(view[1][0] - view[0][0]).toBeCloseTo(15360 / 111320, 6);
    expect(screen.getByTestId('point')).toHaveTextContent('null');
    expect(screen.getByRole('button', { name: 'Run simulation' })).toBeDisabled();

    fireEvent.click(screen.getByText('test map click'));
    fireEvent.click(screen.getByRole('button', { name: 'Run simulation' }));
    await waitFor(() => expect(submit).toHaveBeenCalled());
    expect(submit.mock.calls[0][0].landscape_id).toBe('kresna');
  });

  it('shows the translated error when the ignition is outside the tile', async () => {
    const value = api();
    vi.spyOn(value, 'submit').mockRejectedValue(new ApiError('ignition_outside_landscape'));
    render(<App api={value} />);
    await waitFor(() => expect(screen.getByLabelText('Landscape')).toHaveValue('synthetic-01'));
    fireEvent.click(screen.getByText('test map click'));
    fireEvent.click(screen.getByRole('button', { name: 'Run simulation' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Choose an ignition point inside the landscape.',
    );
  });
});
