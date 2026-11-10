// SPDX-License-Identifier: GPL-3.0-or-later
import { fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import App from '../App';
import { ApiError } from '../api/client';
import { MockApi } from '../api/mock';
import i18n from '../i18n';

vi.mock('../map/MapView', () => ({
  default: (props: { onSelect: (point: { lat: number; lon: number }) => void }) => (
    <button onClick={() => props.onSelect({ lat: 42.74, lon: 25.46 })}>Select ignition</button>
  ),
}));

afterEach(async () => {
  await i18n.changeLanguage('en');
});

describe('public service error messages', () => {
  it.each([
    ['en', 'rate_limited', 'Too many submissions. Please try again later.'],
    ['en', 'limit_exceeded', 'This run exceeds the simulation limits.'],
    ['bg', 'rate_limited', 'Твърде много заявки. Опитайте отново по-късно.'],
    ['bg', 'limit_exceeded', 'Симулацията надвишава допустимите ограничения.'],
  ])('shows %s %s in the run form', async (language, code, message) => {
    await i18n.changeLanguage(language);
    const api = new MockApi();
    vi.spyOn(api, 'submit').mockRejectedValue(new ApiError(code));
    render(<App api={api} />);
    const button = await screen.findByRole('button', {
      name: language === 'bg' ? 'Стартирай симулация' : 'Run simulation',
    });
    fireEvent.click(screen.getByRole('button', { name: 'Select ignition' }));
    fireEvent.click(button);
    expect(await screen.findByRole('alert')).toHaveTextContent(message);
  });
});
