// SPDX-License-Identifier: GPL-3.0-or-later
// Command menu (Ctrl/Cmd+K): landscape, wind, run and language, from the keyboard.
import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import en from '../src/i18n/locales/en/common.json' with { type: 'json' };
import bg from '../src/i18n/locales/bg/common.json' with { type: 'json' };
import { mockApi } from './mockApi';
import { open, twoLandscapes } from './helpers';

test.describe('command menu', () => {
  test.use({ locale: 'en', viewport: { width: 1280, height: 800 } });

  test('runs landscape, wind, run and language commands from the keyboard', async ({ page }) => {
    const api = await mockApi(page);
    await twoLandscapes(page);
    await open(page, en);
    const menu = page.getByRole('dialog', { name: en.commands.title });
    const search = page.getByRole('combobox', { name: en.commands.search });

    // Landscape: filter, then Enter runs the highlighted command.
    await page.keyboard.press('ControlOrMeta+k');
    await expect(menu).toBeVisible();
    await expect(search).toBeFocused();
    expect((await new AxeBuilder({ page }).include('.command-menu').analyze()).violations).toEqual(
      [],
    );
    await search.fill('kresna');
    await expect(menu.getByRole('option')).toHaveCount(1);
    await page.keyboard.press('Enter');
    await expect(menu).toBeHidden();
    await expect(page.getByLabel(en.controls.landscape)).toHaveValue('kresna');

    // Wind: the command moves focus to the field.
    await page.keyboard.press('ControlOrMeta+k');
    await search.fill('wind direction');
    await page.keyboard.press('Enter');
    await expect(page.getByLabel(en.controls.direction)).toBeFocused();
    await page.keyboard.type('90');

    // Run: disabled until there is an ignition point, and it shows its shortcut.
    await page.keyboard.press('ControlOrMeta+k');
    await search.fill('run simulation');
    const run = menu.getByRole('option', { name: new RegExp(en.controls.run) });
    await expect(run).toHaveAttribute('aria-disabled', 'true');
    await expect(run.locator('kbd')).toHaveCount(2);
    await page.keyboard.press('Escape');
    await expect(menu).toBeHidden();
    // Kresna has a baked relief, which replaces the flat map where WebGL is there (T-088); its
    // assumed 2017 ignition point is there with or without WebGL.
    await page.getByRole('button', { name: en.relief.use2017 }).click();
    await page.keyboard.press('ControlOrMeta+k');
    await search.fill('run simulation');
    await page.keyboard.press('Enter');
    await expect(page.getByText(en.status.succeeded, { exact: true })).toBeVisible();
    expect(api.submitted).toHaveLength(1);
    expect(api.submitted[0]).toMatchObject({
      landscape_id: 'kresna',
      wind: { toward_deg: 90 },
    });

    // Language: arrow keys move the highlight among the matches.
    await page.keyboard.press('ControlOrMeta+k');
    await search.fill(en.commands.language);
    await page.keyboard.press('ArrowDown');
    await page.keyboard.press('Enter');
    await expect(page.locator('html')).toHaveAttribute('lang', 'bg');
    await expect(page.getByRole('heading', { name: bg.controls.title, exact: true })).toBeVisible();
  });

  test('opens from the map button, shows its shortcut, and closes with Back', async ({ page }) => {
    await mockApi(page);
    await open(page, en);
    const trigger = page.getByRole('button', { name: en.commands.open });
    await expect(trigger).toHaveAttribute('aria-keyshortcuts', /^(Control|Meta)\+K$/);
    await expect(trigger.locator('kbd')).toHaveCount(2);
    await trigger.click();
    const menu = page.getByRole('dialog', { name: en.commands.title });
    await expect(menu).toBeVisible();
    await page.goBack();
    await expect(menu).toBeHidden();
    // Back closed the menu without leaving the app.
    await expect(page.getByLabel(en.controls.landscape)).toBeVisible();
  });

  test('Escape gives focus back to the control that opened the menu', async ({ page }) => {
    await mockApi(page);
    await open(page, en);
    const menu = page.getByRole('dialog', { name: en.commands.title });
    const trigger = page.getByRole('button', { name: en.commands.open });
    await trigger.click();
    await expect(menu).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(menu).toBeHidden();
    await expect(trigger).toBeFocused();

    // From the keyboard shortcut: back to the field that had focus.
    const direction = page.getByLabel(en.controls.direction);
    await direction.focus();
    await page.keyboard.press('ControlOrMeta+k');
    await expect(menu).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(menu).toBeHidden();
    await expect(direction).toBeFocused();
  });
});
