// SPDX-License-Identifier: GPL-3.0-or-later
// Redesign checks (T-041): the dark theme passes axe, the desktop sheet brings the result
// into view, and on a phone the map comes first with the sheet below it.
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import enCommon from '../src/i18n/locales/en/common.json' with { type: 'json' };
import bgCommon from '../src/i18n/locales/bg/common.json' with { type: 'json' };
import enTime from '../src/i18n/locales/en/time.json' with { type: 'json' };
import bgTime from '../src/i18n/locales/bg/time.json' with { type: 'json' };
import { mockApi } from './mockApi';

// The time control's text loads with it (time.json), apart from the first screen's (common.json).
const en = { ...enCommon, ...enTime };
const bg = { ...bgCommon, ...bgTime };

async function runToResult(page: Page, locale: typeof en): Promise<void> {
  await page.goto('/map');
  await expect(page.getByLabel(locale.controls.landscape)).toHaveValue('synthetic-01');
  await page.getByRole('application', { name: locale.map.label }).click();
  await page.getByRole('button', { name: locale.controls.run }).click();
  await expect(page.locator('.probability-image')).toBeVisible();
}

async function noViolations(page: Page): Promise<void> {
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations).toEqual([]);
}

for (const [language, locale] of [
  ['en', en],
  ['bg', bg],
] as const) {
  for (const viewport of [
    { width: 1280, height: 800 },
    { width: 360, height: 780 },
  ]) {
    test.describe(`dark theme ${language} ${viewport.width}px`, () => {
      test.use({ locale: language, colorScheme: 'dark', viewport });

      test('empty and result states pass axe', async ({ page }) => {
        await mockApi(page);
        await page.goto('/map');
        await expect(page.getByLabel(locale.controls.landscape)).toHaveValue('synthetic-01');
        await noViolations(page);
        await page.getByRole('application', { name: locale.map.label }).click();
        await page.getByRole('button', { name: locale.controls.run }).click();
        await expect(page.locator('.probability-image')).toBeVisible();
        await noViolations(page);
      });

      test('a translated error passes axe', async ({ page }) => {
        await mockApi(page, { submitError: 'ignition_not_burnable' });
        await page.goto('/map');
        await expect(page.getByLabel(locale.controls.landscape)).toHaveValue('synthetic-01');
        await page.getByRole('application', { name: locale.map.label }).click();
        await page.getByRole('button', { name: locale.controls.run }).click();
        await expect(page.getByRole('alert')).toHaveText(locale.errors.ignition_not_burnable);
        await noViolations(page);
      });
    });
  }
}

test.describe('desktop layout', () => {
  test.use({ locale: 'en', viewport: { width: 1280, height: 800 } });

  // T-057: the map fills the window and the panel floats over its left edge.
  test('the map fills the page, the panel floats over it and the result comes into view', async ({
    page,
  }) => {
    await mockApi(page);
    await runToResult(page, en);
    const map = await page.locator('.map').boundingBox();
    const panel = await page.locator('.panel').boundingBox();
    const sheet = await page.locator('.sheet').boundingBox();
    expect(map!.x).toBe(0);
    expect(map!.width).toBe(1280);
    expect(panel!.x).toBeGreaterThan(0);
    expect(sheet!.x).toBeGreaterThanOrEqual(panel!.x);
    expect(sheet!.x + sheet!.width).toBeLessThanOrEqual(panel!.x + panel!.width + 1);
    expect(panel!.x + panel!.width).toBeLessThan(map!.width / 2);
    // T-053: the time control comes first in the result and is what the person looks at, so it
    // must be in view. The legend and the opacity slider follow it; the sheet scrolls to them.
    await expect(page.getByRole('slider', { name: en.time.slider })).toBeInViewport();
    await page.getByRole('img', { name: en.overlay.legend }).scrollIntoViewIfNeeded();
    await expect(page.getByRole('img', { name: en.overlay.legend })).toBeInViewport();
    await expect(page.getByRole('slider', { name: en.overlay.opacity })).toBeInViewport();
    expect(await page.evaluate(() => document.documentElement.scrollHeight - innerHeight)).toBe(0);
  });
});

test.describe('phone layout', () => {
  test.use({ locale: 'bg', viewport: { width: 360, height: 780 } });

  test('the map comes first and the sheet follows it', async ({ page }) => {
    await mockApi(page);
    await page.goto('/map');
    await expect(page.getByLabel(bg.controls.landscape)).toHaveValue('synthetic-01');
    const map = await page.locator('.map').boundingBox();
    const sheet = await page.locator('.sheet').boundingBox();
    expect(map!.y).toBeLessThan(sheet!.y);
    expect(map!.width).toBe(360);
    await expect(page.locator('.map')).toBeInViewport();
  });
});
