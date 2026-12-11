// SPDX-License-Identifier: GPL-3.0-or-later
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import enCommon from '../src/i18n/locales/en/common.json' with { type: 'json' };
import bgCommon from '../src/i18n/locales/bg/common.json' with { type: 'json' };
import enTime from '../src/i18n/locales/en/time.json' with { type: 'json' };
import bgTime from '../src/i18n/locales/bg/time.json' with { type: 'json' };
import enWind from '../src/i18n/locales/en/wind.json' with { type: 'json' };
import bgWind from '../src/i18n/locales/bg/wind.json' with { type: 'json' };
import { mockApi } from './mockApi';

// The time control's text loads with it (time.json), apart from the first screen's (common.json).
const en = { ...enCommon, ...enTime };
const bg = { ...bgCommon, ...bgTime };

async function audit(page: Page): Promise<void> {
  const results = await new AxeBuilder({ page }).analyze();
  await test.info().attach('axe-results', {
    body: JSON.stringify(results, null, 2),
    contentType: 'application/json',
  });
  expect(results.violations).toEqual([]);
}

for (const [language, locale, wind] of [
  ['en', en, enWind],
  ['bg', bg, bgWind],
] as const) {
  test.describe(`accessibility ${language}`, () => {
    test.use({ locale: language, viewport: { width: 360, height: 780 } });

    test('keyboard simulation, visible focus, numeric legend and mobile targets', async ({
      page,
    }) => {
      const api = await mockApi(page);
      await page.goto('/map');
      await expect(page.getByLabel(locale.controls.landscape)).toHaveValue('synthetic-01');
      await expect(page.getByRole('slider', { name: wind.wind.label })).toBeVisible();
      await audit(page);
      // Tab through controls in DOM order. Native fields and Leaflet controls remain usable.
      for (const control of [
        page.getByLabel(locale.language.label),
        // T-057: the theme button follows the language select in the masthead.
        page.getByRole('button', { name: new RegExp(`^${locale.theme.label.split('{{')[0]}`) }),
        page.getByLabel(locale.controls.landscape),
        page.getByLabel(locale.controls.speed),
        page.getByLabel(locale.controls.direction),
        // T-035: the compass dial, then the presets (none is checked after ArrowUp on the field: the first is the stop), follow the field.
        page.getByRole('slider', { name: wind.wind.label }),
        page.getByRole('radio', { name: `${wind.wind.names.N}, 0°`, exact: true }),
        // The current-wind button is disabled without an ignition point; the attribution link is a stop.
        page.getByRole('link', { name: 'Open-Meteo.com' }),
        page.getByRole('link', { name: 'CC BY 4.0' }),
        // The simulated time: hours, then minutes (ADR-0029).
        page.getByLabel(locale.controls.hours, { exact: true }),
        page.getByLabel(locale.controls.minutes, { exact: true }),
        page.getByRole('application', { name: locale.map.label }),
      ]) {
        await page.keyboard.press('Tab');
        await expect(control).toBeFocused();
        if ((await control.getAttribute('type')) === 'number') {
          await page.keyboard.press('ArrowUp');
        }
        expect(await control.evaluate((e) => getComputedStyle(e).outlineStyle)).toBe('solid');
      }
      const map = page.getByRole('application', { name: locale.map.label });
      await expect(map).toHaveAccessibleDescription(/.+/);
      await page.keyboard.press('Enter');
      await expect(page.locator('.coordinates')).toContainText(
        locale.controls.coordinates.split('{{')[0],
      );
      const first = await page.locator('.coordinates').textContent();
      await page.keyboard.press('ArrowRight');
      await expect(page.locator('.leaflet-map-pane')).not.toHaveClass(/leaflet-pan-anim/);
      await page.keyboard.press('Space');
      await expect(page.locator('.coordinates')).not.toHaveText(first!);
      for (const label of [locale.map.zoomIn, locale.map.zoomOut]) {
        await page.keyboard.press('Tab');
        await expect(page.getByRole('button', { name: label, exact: true })).toBeFocused();
        await page.keyboard.press('Enter');
      }
      await page.keyboard.press('Shift+Tab');
      await page.keyboard.press('Shift+Tab');
      await page.keyboard.press('Shift+Tab');
      await expect(page.getByRole('button', { name: locale.controls.run })).toBeFocused();
      await page.keyboard.press('Enter');
      await expect(page.getByText(locale.status.succeeded, { exact: true })).toBeVisible();
      await expect(page.locator('.run-status')).toHaveAttribute('aria-live', 'polite');
      await expect(page.getByRole('slider', { name: locale.overlay.opacity })).toBeVisible();
      await expect(page.locator('.legend-ticks')).toContainText('50');
      const slider = page.getByRole('slider', { name: locale.overlay.opacity });
      // T-053: the time control puts two stops before the opacity slider, play and the moment.
      await page.keyboard.press('Tab');
      await expect(page.getByRole('button', { name: locale.time.play, exact: true })).toBeFocused();
      await page.keyboard.press('Tab');
      await expect(page.getByRole('slider', { name: locale.time.slider })).toBeFocused();
      await page.keyboard.press('Tab');
      await expect(slider).toBeFocused();
      await page.keyboard.press('ArrowLeft');
      await expect(slider).toHaveValue('0.7');
      expect(api.submitted).toHaveLength(1);
      for (const target of await page.locator('button, input, select, a').all()) {
        const box = await target.boundingBox();
        expect(box!.width).toBeGreaterThanOrEqual(44);
        expect(box!.height).toBeGreaterThanOrEqual(44);
      }
      expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBe(0);
      await audit(page);
      await page.screenshot({
        path: test.info().outputPath('mobile.png'),
        fullPage: true,
      });
    });

    test('translated error is announced and passes axe', async ({ page }) => {
      await mockApi(page, { submitError: 'ignition_outside_landscape' });
      await page.goto('/map');
      await expect(page.getByLabel(locale.controls.landscape)).toHaveValue('synthetic-01');
      const map = page.getByRole('application', { name: locale.map.label });
      await map.focus();
      await page.keyboard.press('Enter');
      await page.getByRole('button', { name: locale.controls.run }).click();
      await expect(page.getByRole('alert')).toHaveText(locale.errors.ignition_outside_landscape);
      await audit(page);
    });
  });
}
