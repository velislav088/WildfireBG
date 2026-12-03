// SPDX-License-Identifier: GPL-3.0-or-later
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import App from '../App';
import { MockApi } from '../api/mock';
import { ApiError } from '../api/client';
import '../i18n';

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

describe('map run controls', () => {
  beforeEach(() => {
    vi.spyOn(MockApi.prototype, 'probability').mockImplementation(
      async () =>
        Uint8Array.from(readFileSync(resolve('src/test/fixtures/burn_probability.tif'))).buffer,
    );
  });
  it('selects coordinates, validates wind, submits and shows a successful probability overlay', async () => {
    render(<App api={new MockApi()} />);
    const button = await screen.findByRole('button', { name: 'Run simulation' });
    expect(button).toBeDisabled();
    fireEvent.click(screen.getByText('test map click'));
    expect(screen.getByText(/42.74.*25.46/)).toBeInTheDocument();
    const speed = screen.getByLabelText('Wind speed');
    fireEvent.change(speed, { target: { value: '31' } });
    expect(button).toBeDisabled();
    fireEvent.change(speed, { target: { value: '6' } });
    fireEvent.change(screen.getByLabelText('Wind toward'), { target: { value: '361' } });
    expect(button).toBeDisabled();
    fireEvent.change(screen.getByLabelText('Wind toward'), { target: { value: '225' } });
    fireEvent.click(button);
    // The label says "Run" once: the id is shown without its "run_" prefix, whole in the title.
    expect(await screen.findByText('Run mock_1')).toHaveAttribute('title', 'run_mock_1');
    await waitFor(() => expect(screen.getByTestId('probability-layer')).toBeInTheDocument());
    expect(
      screen.getByRole('img', { name: 'Burn probability from 0 to 100 percent' }),
    ).toBeInTheDocument();
    expect(screen.getByText('Succeeded')).toBeInTheDocument();
    expect(
      screen.getByText(/Elevation: produced using Copernicus WorldDEM-30/),
    ).toBeInTheDocument();
  });

  it('names the page in the tab and links to the other pages', async () => {
    render(<App api={new MockApi()} />);
    await screen.findByRole('button', { name: 'Run simulation' });
    expect(document.title).toBe('WildfireBG: Map');
    const pages = screen.getByRole('navigation', { name: 'Pages' });
    const links = [...pages.querySelectorAll('a')].map((link) => link.getAttribute('href'));
    expect(links).toEqual(['/', '/guide', '/how-it-works', '/method', '/cluster']);
  });

  it('keeps opacity across replacement runs', async () => {
    render(<App api={new MockApi()} />);
    await screen.findByRole('button', { name: 'Run simulation' });
    fireEvent.click(screen.getByText('test map click'));
    fireEvent.click(screen.getByRole('button', { name: 'Run simulation' }));
    const slider = await screen.findByRole('slider', { name: 'Overlay opacity' });
    fireEvent.change(slider, { target: { value: '0.25' } });
    fireEvent.click(screen.getByRole('button', { name: 'Run simulation' }));
    await screen.findByText(/Run mock_2/);
    expect(await screen.findByRole('slider', { name: 'Overlay opacity' })).toHaveValue('0.25');
  });

  it('shows a translated error and no layer when decoding fails', async () => {
    vi.spyOn(MockApi.prototype, 'probability').mockResolvedValue(new ArrayBuffer(4));
    render(<App api={new MockApi()} />);
    await screen.findByRole('button', { name: 'Run simulation' });
    fireEvent.click(screen.getByText('test map click'));
    fireEvent.click(screen.getByRole('button', { name: 'Run simulation' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'The simulation engine could not complete this run.',
    );
    expect(screen.queryByTestId('probability-layer')).not.toBeInTheDocument();
  });

  it('does not draw a layer for a failed engine run', async () => {
    const api = new MockApi();
    const read = api.run.bind(api);
    vi.spyOn(api, 'run').mockImplementation(async (id) => ({
      ...(await read(id)),
      state: 'failed',
      error: { code: 'engine_error', message: 'developer detail', details: {} },
    }));
    render(<App api={api} />);
    await screen.findByRole('button', { name: 'Run simulation' });
    fireEvent.click(screen.getByText('test map click'));
    fireEvent.click(screen.getByRole('button', { name: 'Run simulation' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'The simulation engine could not complete this run.',
    );
    expect(screen.queryByTestId('probability-layer')).not.toBeInTheDocument();
  });

  it.each(['engine_error', 'unknown_future_code'])('translates %s', async (code) => {
    const api = new MockApi();
    vi.spyOn(api, 'submit').mockRejectedValue(new ApiError(code));
    render(<App api={api} />);
    await screen.findByRole('button', { name: 'Run simulation' });
    fireEvent.click(screen.getByText('test map click'));
    fireEvent.click(screen.getByRole('button', { name: 'Run simulation' }));
    const alert = await screen.findByRole('alert');
    expect(alert.textContent).toBe(
      code === 'engine_error'
        ? 'The simulation engine could not complete this run.'
        : 'Something went wrong. Please try again.',
    );
  });
});
