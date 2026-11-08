// SPDX-License-Identifier: GPL-3.0-or-later
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import App from '../App';
import { MockApi } from '../api/mock';
import { ApiError } from '../api/client';
import '../i18n';

vi.mock('../map/MapView', () => ({
  default: (props: {
    onSelect: (point: { lat: number; lon: number }) => void;
    result: unknown;
  }) => (
    <div>
      <button onClick={() => props.onSelect({ lat: 42.7, lon: 25.5 })}>test map click</button>
      {props.result ? <div data-testid="placeholder" /> : null}
    </div>
  ),
}));

describe('map run controls', () => {
  it('selects coordinates, validates wind, submits and shows a successful placeholder', async () => {
    render(<App api={new MockApi()} />);
    const button = await screen.findByRole('button', { name: 'Run simulation' });
    expect(button).toBeDisabled();
    fireEvent.click(screen.getByText('test map click'));
    expect(screen.getByText(/42.7.*25.5/)).toBeInTheDocument();
    const speed = screen.getByLabelText('Wind speed');
    fireEvent.change(speed, { target: { value: '31' } });
    expect(button).toBeDisabled();
    fireEvent.change(speed, { target: { value: '6' } });
    fireEvent.change(screen.getByLabelText('Wind toward'), { target: { value: '361' } });
    expect(button).toBeDisabled();
    fireEvent.change(screen.getByLabelText('Wind toward'), { target: { value: '225' } });
    fireEvent.click(button);
    await screen.findByText(/run_mock_1/);
    await waitFor(() => expect(screen.getByTestId('placeholder')).toBeInTheDocument());
    expect(screen.getByText('Succeeded')).toBeInTheDocument();
    expect(screen.getByText(/Elevation: Copernicus DEM/)).toBeInTheDocument();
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
