// SPDX-License-Identifier: GPL-3.0-or-later
import { expect, test } from '@playwright/test';
import en from '../src/i18n/locales/en/common.json' with { type: 'json' };
import bg from '../src/i18n/locales/bg/common.json' with { type: 'json' };
import { mockApi } from './mockApi';

test.use({ locale: 'bg-BG', viewport: { width: 360, height: 780 } });

test('switches a completed result without losing map state and remembers the choice', async ({
  page,
}) => {
  const api = await mockApi(page);
  await page.goto('/map');
  await expect(page.locator('html')).toHaveAttribute('lang', 'bg');
  await expect(page.getByLabel(bg.controls.landscape)).toHaveValue('synthetic-01');
  await page.getByRole('application', { name: bg.map.label }).click();
  await page.getByRole('button', { name: bg.controls.run }).click();
  await expect(page.locator('.probability-image')).toBeVisible();
  const image = page.locator('.probability-image');
  const width = await image.evaluate((element) => element.getBoundingClientRect().width);
  await page.getByRole('button', { name: bg.map.zoomIn, exact: true }).click();
  await expect
    .poll(() => image.evaluate((element) => Number.parseFloat(element.style.width)))
    .toBeGreaterThan(width * 1.5);
  await expect(page.locator('.map')).not.toHaveClass(/leaflet-zoom-anim/);
  const pixels = () => image.evaluate((element) => (element as HTMLCanvasElement).toDataURL());
  const source = await pixels();
  const marker = await page.locator('.leaflet-interactive').getAttribute('d');
  await page.getByLabel(bg.overlay.opacity).fill('0.25');
  await expect(image).toHaveCSS('opacity', '0.25');
  const bounds = await image.getAttribute('style');
  await page.getByLabel(bg.language.label).selectOption('en');
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await expect(page.getByRole('img', { name: en.overlay.legend })).toBeVisible();
  expect(await pixels()).toBe(source);
  await expect(image).toHaveAttribute('style', bounds!);
  await expect(page.locator('.leaflet-interactive')).toHaveAttribute('d', marker!);
  await expect(image).toHaveCSS('opacity', '0.25');
  await expect(page.locator('.leaflet-interactive')).toHaveCount(1);
  await expect(page.getByRole('button', { name: en.map.zoomIn, exact: true })).toBeVisible();
  await expect(page.getByLabel(en.controls.speed)).toHaveValue('6');
  expect(api.submitted).toHaveLength(1);
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await expect(page.getByLabel(en.language.label)).toHaveValue('en');
});

test('switches and submits when localStorage is blocked', async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, 'localStorage', {
      get() {
        throw new Error('blocked');
      },
    });
  });
  await mockApi(page, { submitError: 'invalid_request' });
  await page.goto('/map');
  await expect(page.getByLabel(bg.controls.landscape)).toHaveValue('synthetic-01');
  await page.getByLabel(bg.language.label).selectOption('en');
  await page.getByRole('application', { name: en.map.label }).click();
  await page.getByRole('button', { name: en.controls.run }).click();
  await expect(page.getByRole('alert')).toHaveText(en.errors.invalid_request);
  await page.getByLabel(en.language.label).selectOption('bg');
  await expect(page.getByRole('alert')).toHaveText(bg.errors.invalid_request);
});
