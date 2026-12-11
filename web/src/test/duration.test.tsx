// SPDX-License-Identifier: GPL-3.0-or-later
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import App from '../App';
import { MockApi } from '../api/mock';
import i18n from '../i18n';

vi.mock('../map/MapView', () => ({
  default: (props: { onSelect: (point: { lat: number; lon: number }) => void }) => (
    <button onClick={() => props.onSelect({ lat: 42.74, lon: 25.46 })}>test map click</button>
  ),
}));

async function submittedSteps(choice: string | null): Promise<number> {
  const api = new MockApi();
  const submit = vi.spyOn(api, 'submit');
  render(<App api={api} />);
  await screen.findByRole('button', { name: 'Run simulation' });
  fireEvent.click(screen.getByText('test map click'));
  if (choice) fireEvent.click(screen.getByRole('radio', { name: new RegExp(choice) }));
  fireEvent.click(screen.getByRole('button', { name: 'Run simulation' }));
  await waitFor(() => expect(submit).toHaveBeenCalled());
  return submit.mock.calls[0][0].max_steps;
}

describe('simulation length', () => {
  it('offers exactly three choices and defaults to Standard', async () => {
    render(<App api={new MockApi()} />);
    await screen.findByRole('button', { name: 'Run simulation' });
    const radios = screen.getAllByRole('radio');
    expect(radios).toHaveLength(3);
    expect(screen.getByRole('radio', { name: /Standard/ })).toBeChecked();
    expect(screen.getByRole('radio', { name: /Short/ })).toHaveAccessibleName(/100 steps/);
    expect(screen.queryByText(/minutes|hours/i)).toBeNull();
  });

  it.each([
    [null, 400],
    ['Short', 100],
    ['Standard', 400],
    ['Long', 1000],
  ])('sends the chosen length as max_steps (%s)', async (choice, steps) => {
    expect(await submittedSteps(choice)).toBe(steps);
  });

  it('warns that a long run takes longer, and only then', async () => {
    render(<App api={new MockApi()} />);
    await screen.findByRole('button', { name: 'Run simulation' });
    expect(screen.queryByText('A long run takes longer to finish.')).toBeNull();
    fireEvent.click(screen.getByRole('radio', { name: /Long/ }));
    expect(screen.getByText('A long run takes longer to finish.')).toBeInTheDocument();
  });

  it('has Bulgarian labels', async () => {
    await i18n.changeLanguage('bg');
    render(<App api={new MockApi()} />);
    expect(await screen.findByRole('radio', { name: /Дълга/ })).toBeInTheDocument();
    expect(
      screen.getByRole('group', { name: 'Продължителност на симулацията' }),
    ).toBeInTheDocument();
    await i18n.changeLanguage('en');
  });
});
