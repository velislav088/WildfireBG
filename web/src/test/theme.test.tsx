// SPDX-License-Identifier: GPL-3.0-or-later
import { afterEach, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ThemeButton from '../ui/ThemeButton';
import { THEME_KEY, nextTheme, readTheme } from '../ui/theme';
import i18n from '../i18n';

afterEach(async () => {
  localStorage.clear();
  delete document.documentElement.dataset.theme;
  vi.restoreAllMocks();
  await i18n.changeLanguage('en');
});

it('steps through system, light, dark and back', () => {
  expect(nextTheme('system')).toBe('light');
  expect(nextTheme('light')).toBe('dark');
  expect(nextTheme('dark')).toBe('system');
});

it('follows the system by default and forces a choice with an attribute', async () => {
  render(<ThemeButton />);
  const button = screen.getByRole('button', { name: 'Theme: System' });
  expect(document.documentElement.dataset.theme).toBeUndefined();
  await userEvent.click(button);
  expect(document.documentElement.dataset.theme).toBe('light');
  expect(localStorage.getItem(THEME_KEY)).toBe('light');
  await userEvent.click(screen.getByRole('button', { name: 'Theme: Light' }));
  expect(document.documentElement.dataset.theme).toBe('dark');
  await userEvent.click(screen.getByRole('button', { name: 'Theme: Dark' }));
  expect(document.documentElement.dataset.theme).toBeUndefined();
  expect(localStorage.getItem(THEME_KEY)).toBeNull();
});

it('restores a saved choice and ignores anything else', () => {
  localStorage.setItem(THEME_KEY, 'dark');
  expect(readTheme()).toBe('dark');
  localStorage.setItem(THEME_KEY, 'purple');
  expect(readTheme()).toBe('system');
});

it('works when storage throws', async () => {
  vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
    throw new Error('blocked');
  });
  vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
    throw new Error('blocked');
  });
  render(<ThemeButton />);
  await userEvent.click(screen.getByRole('button', { name: 'Theme: System' }));
  expect(document.documentElement.dataset.theme).toBe('light');
});

it('names the choice in Bulgarian', async () => {
  await i18n.changeLanguage('bg');
  render(<ThemeButton />);
  expect(screen.getByRole('button', { name: 'Тема: Системна' })).toBeInTheDocument();
});
