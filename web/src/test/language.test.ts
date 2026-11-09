// SPDX-License-Identifier: GPL-3.0-or-later
import { afterEach, expect, it, vi } from 'vitest';

afterEach(() => {
  localStorage.clear();
  vi.restoreAllMocks();
  vi.resetModules();
});

it('defaults to the browser Bulgarian regional locale', async () => {
  vi.spyOn(navigator, 'languages', 'get').mockReturnValue(['bg-BG', 'en']);
  const { default: i18n } = await import('../i18n');
  expect(i18n.resolvedLanguage).toBe('bg');
  expect(i18n.t('controls.run')).toBe('Стартирай симулация');
});

it('prefers a saved choice and persists a language change', async () => {
  localStorage.setItem('wildfirebg.language', 'bg');
  const { default: i18n } = await import('../i18n');
  expect(i18n.resolvedLanguage).toBe('bg');
  await i18n.changeLanguage('en');
  expect(localStorage.getItem('wildfirebg.language')).toBe('en');
});

it('ignores an unsupported saved choice and falls back to English', async () => {
  localStorage.setItem('wildfirebg.language', 'fr');
  vi.spyOn(navigator, 'languages', 'get').mockReturnValue(['fr-FR']);
  const { default: i18n } = await import('../i18n');
  expect(i18n.resolvedLanguage).toBe('en');
});

it('can start and switch languages when storage access throws', async () => {
  vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
    throw new Error('blocked');
  });
  vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
    throw new Error('blocked');
  });
  vi.spyOn(navigator, 'languages', 'get').mockReturnValue(['bg']);
  const { default: i18n } = await import('../i18n');
  expect(i18n.resolvedLanguage).toBe('bg');
  await expect(i18n.changeLanguage('en')).resolves.toBeDefined();
  expect(i18n.resolvedLanguage).toBe('en');
});
