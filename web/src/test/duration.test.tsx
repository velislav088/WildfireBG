// SPDX-License-Identifier: GPL-3.0-or-later
// The run form's simulated time (ADR-0029, item 10): hours and minutes, sent as horizon_min.
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import App from '../App';
import { MockApi } from '../api/mock';
import type { RunRequest } from '../api/types';
import { MAX_HORIZON_MIN } from '../map/duration';
import i18n from '../i18n';

vi.mock('../map/MapView', () => ({
  default: (props: { onSelect: (point: { lat: number; lon: number }) => void }) => (
    <button onClick={() => props.onSelect({ lat: 42.74, lon: 25.46 })}>test map click</button>
  ),
}));

const hoursField = () => screen.getByLabelText('Hours', { exact: true });
const minutesField = () => screen.getByLabelText('Minutes', { exact: true });

async function submitted(hours?: string, minutes?: string): Promise<RunRequest> {
  const api = new MockApi();
  const submit = vi.spyOn(api, 'submit');
  render(<App api={api} />);
  await screen.findByRole('button', { name: 'Run simulation' });
  fireEvent.click(screen.getByText('test map click'));
  if (hours !== undefined) fireEvent.change(hoursField(), { target: { value: hours } });
  if (minutes !== undefined) fireEvent.change(minutesField(), { target: { value: minutes } });
  fireEvent.click(screen.getByRole('button', { name: 'Run simulation' }));
  await waitFor(() => expect(submit).toHaveBeenCalled());
  return submit.mock.calls[0][0];
}

describe('simulated time', () => {
  it('asks for hours and minutes, one hour by default', async () => {
    render(<App api={new MockApi()} />);
    await screen.findByRole('button', { name: 'Run simulation' });
    expect(screen.getByRole('group', { name: 'Simulated time' })).toBeInTheDocument();
    expect(hoursField()).toHaveValue(1);
    expect(minutesField()).toHaveValue(0);
    expect(screen.queryAllByRole('radio', { name: /steps/ })).toHaveLength(0);
  });

  it.each([
    [undefined, undefined, 60],
    ['2', '30', 150],
    ['0', '45', 45],
    [String(MAX_HORIZON_MIN / 60), '0', MAX_HORIZON_MIN],
  ])('sends %s h %s min as horizon_min and never max_steps', async (hours, minutes, expected) => {
    const request = await submitted(hours, minutes);
    expect(request.horizon_min).toBe(expected);
    expect(request).not.toHaveProperty('max_steps');
  });

  it('marks both fields invalid and announces why, for 12 h 1 min', async () => {
    render(<App api={new MockApi()} />);
    await screen.findByRole('button', { name: 'Run simulation' });
    fireEvent.change(hoursField(), { target: { value: String(MAX_HORIZON_MIN / 60) } });
    fireEvent.change(minutesField(), { target: { value: '1' } });
    for (const field of [hoursField(), minutesField()]) {
      expect(field).toHaveAttribute('aria-invalid', 'true');
      expect(field).toHaveAccessibleDescription(/from 1 minute to 12 hours/);
    }
    expect(
      screen.getByText(/from 1 minute to 12 hours/).closest('[aria-live="polite"]'),
    ).not.toBeNull();
    fireEvent.change(minutesField(), { target: { value: '0' } });
    expect(hoursField()).not.toHaveAttribute('aria-invalid', 'true');
  });

  it('refuses zero and more than the cap, and then cannot run', async () => {
    render(<App api={new MockApi()} />);
    await screen.findByRole('button', { name: 'Run simulation' });
    fireEvent.click(screen.getByText('test map click'));
    const run = screen.getByRole('button', { name: 'Run simulation' });
    expect(run).toBeEnabled();
    fireEvent.change(hoursField(), { target: { value: '0' } });
    expect(screen.getByText(/from 1 minute to 12 hours/)).toBeInTheDocument();
    expect(run).toBeDisabled();
    fireEvent.change(hoursField(), { target: { value: String(MAX_HORIZON_MIN / 60) } });
    fireEvent.change(minutesField(), { target: { value: '1' } });
    expect(run).toBeDisabled();
    fireEvent.change(minutesField(), { target: { value: '0' } });
    expect(run).toBeEnabled();
  });

  it("shows the steps for the landscape's own step length, and warns about a long run", async () => {
    render(<App api={new MockApi()} />);
    await screen.findByRole('button', { name: 'Run simulation' });
    // The demo landscape's step is 6 s: one hour is 600 steps.
    expect(screen.getByText(/600 steps of the model/)).toBeInTheDocument();
    expect(screen.queryByText(/A long run takes longer/)).toBeNull();
    fireEvent.change(hoursField(), { target: { value: '3' } });
    expect(screen.getByText(/1,800 steps of the model/)).toBeInTheDocument();
    expect(screen.getByText(/A long run takes longer/)).toBeInTheDocument();
  });

  it('shows no step count for a landscape without a step length', async () => {
    const api = new MockApi();
    const [landscape] = await api.landscapes();
    vi.spyOn(api, 'landscapes').mockResolvedValue([{ ...landscape, time_step_s: undefined }]);
    render(<App api={api} />);
    await screen.findByRole('button', { name: 'Run simulation' });
    await waitFor(() => expect(screen.queryByText(/steps of the model/)).toBeNull());
  });

  it('has Bulgarian labels', async () => {
    await i18n.changeLanguage('bg');
    render(<App api={new MockApi()} />);
    expect(await screen.findByRole('group', { name: 'Симулирано време' })).toBeInTheDocument();
    expect(screen.getByLabelText('Часове')).toBeInTheDocument();
    expect(screen.getByLabelText('Минути')).toBeInTheDocument();
    await i18n.changeLanguage('en');
  });
});
