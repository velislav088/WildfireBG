// SPDX-License-Identifier: GPL-3.0-or-later
// Phone bottom sheet: swipe down to hide it, a button to bring it back, Back to close it again.
import { expect, test } from '@playwright/test';
import en from '../src/i18n/locales/en/common.json' with { type: 'json' };
import { mockApi } from './mockApi';
import { open } from './helpers';

test.describe('phone sheet', () => {
  test.use({ locale: 'en', viewport: { width: 360, height: 780 }, hasTouch: true });

  test('Back closes the command menu before the reopened sheet', async ({ page }) => {
    await mockApi(page);
    await open(page, en);
    await page.getByRole('button', { name: en.controls.hideSheet }).click();
    await page.getByRole('button', { name: en.controls.showSheet }).click();
    await page.getByRole('button', { name: en.commands.open }).click();
    const menu = page.getByRole('dialog', { name: en.commands.title });
    await expect(menu).toBeVisible();

    await page.goBack();
    await expect(menu).toBeHidden();
    await expect(page.locator('.sheet-body')).toHaveJSProperty('inert', false);
    await expect(page.getByRole('button', { name: en.controls.hideSheet })).toBeVisible();

    await page.goBack();
    await expect(page.locator('.sheet-body')).toHaveJSProperty('inert', true);
    await expect(page.getByRole('button', { name: en.controls.showSheet })).toBeVisible();
    expect(page.url()).toMatch(/127\.0\.0\.1:4173\/map$/);
  });

  test('swipe hides the sheet, the button and Back work from the keyboard', async ({ page }) => {
    await mockApi(page);
    await open(page, en);
    const landscape = page.getByLabel(en.controls.landscape);
    const handle = page.locator('.sheet-handle');
    const map = page.locator('.map');
    const before = (await map.boundingBox())!.height;

    // Swipe down on the handle.
    const box = (await handle.boundingBox())!;
    await page.mouse.move(box.x + box.width / 2, box.y + 10);
    await page.mouse.down();
    await page.mouse.move(box.x + box.width / 2, box.y + 60, { steps: 4 });
    await page.mouse.move(box.x + box.width / 2, box.y + 130, { steps: 4 });
    await page.mouse.up();
    await expect(landscape).not.toBeInViewport();
    await expect(page.locator('.sheet-body')).toHaveJSProperty('inert', true);
    await expect.poll(async () => (await map.boundingBox())!.height).toBeGreaterThan(before);

    // Keyboard: the map button brings the sheet back.
    const toggle = page.getByRole('button', { name: en.controls.showSheet });
    await toggle.focus();
    await page.keyboard.press('Enter');
    await expect(page.getByRole('button', { name: en.controls.hideSheet })).toHaveAttribute(
      'aria-expanded',
      'true',
    );
    await expect(page.locator('.sheet-body')).toHaveJSProperty('inert', false);

    // Back closes the sheet the user reopened, and stays in the app.
    await page.goBack();
    await expect(page.getByRole('button', { name: en.controls.showSheet })).toHaveAttribute(
      'aria-expanded',
      'false',
    );
    expect(page.url()).toMatch(/127\.0\.0\.1:4173\/map$/);
  });
});
