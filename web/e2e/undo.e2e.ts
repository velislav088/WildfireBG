// SPDX-License-Identifier: GPL-3.0-or-later
// Undo toast: clearing a result, or changing the landscape under it, can be undone.
import { expect, test } from '@playwright/test';
import en from '../src/i18n/locales/en/common.json' with { type: 'json' };
import bg from '../src/i18n/locales/bg/common.json' with { type: 'json' };
import { mockApi } from './mockApi';
import { open, runToResult, twoLandscapes } from './helpers';

for (const [language, locale] of [
  ['en', en],
  ['bg', bg],
] as const) {
  test.describe(`undo ${language}`, () => {
    test.use({ locale: language, viewport: { width: 1280, height: 800 } });

    test('clearing a result can be undone without running again', async ({ page }) => {
      const api = await mockApi(page);
      await open(page, locale);
      await runToResult(page, locale);
      const overlay = page.locator('img.probability-image');

      await page.getByRole('button', { name: locale.controls.clear }).click();
      const status = page.getByRole('status').filter({ hasText: locale.undo.cleared });
      await expect(status).toBeVisible();
      await expect(overlay).toHaveCount(0);

      await status.getByRole('button', { name: locale.undo.action }).click();
      await expect(overlay).toBeVisible();
      await expect(page.getByRole('slider', { name: locale.overlay.opacity })).toBeVisible();
      await expect(page.getByText(locale.undo.cleared)).toHaveCount(0);
      expect(api.submitted).toHaveLength(1);
    });

    test('changing the landscape is undone with the keyboard shortcut', async ({ page }) => {
      await mockApi(page);
      await twoLandscapes(page);
      await open(page, locale);
      await runToResult(page, locale);
      const select = page.getByLabel(locale.controls.landscape);

      await select.selectOption('kresna');
      await expect(page.getByText(locale.undo.landscapeCleared)).toBeVisible();
      await expect(page.locator('img.probability-image')).toHaveCount(0);

      await page.locator('body').click({ position: { x: 5, y: 790 } });
      await page.keyboard.press('ControlOrMeta+z');
      await expect(select).toHaveValue('synthetic-01');
      await expect(page.locator('img.probability-image')).toBeVisible();
      await expect(page.getByText(locale.undo.landscapeCleared)).toHaveCount(0);
    });

    test('the toast can be dismissed and does not leave while hovered', async ({ page }) => {
      await mockApi(page);
      await open(page, locale);
      await runToResult(page, locale);
      await page.getByRole('button', { name: locale.controls.clear }).click();
      const toast = page.locator('.toast');
      await toast.hover();
      // Longer than the 8 s dwell: a hovered toast stays.
      await page.waitForTimeout(8500);
      await expect(toast).toBeVisible();
      await toast.getByRole('button', { name: locale.undo.dismiss }).click();
      await expect(toast).toHaveCount(0);
    });
  });
}
