// SPDX-License-Identifier: GPL-3.0-or-later
// End-to-end flows of T-009 (WIL-27): success, documented error, and the 360 px layout.
// Selectors use roles and labels; visible text comes from the active locale file.
import { expect, test, type Page } from '@playwright/test';
import english from '../src/i18n/locales/en/common.json' with { type: 'json' };
import bulgarian from '../src/i18n/locales/bg/common.json' with { type: 'json' };
import { mockApi } from './mockApi';

for (const [language, locale] of [
  ['en', english],
  ['bg', bulgarian],
] as const) {
  test.describe(language, () => {
    test.use({ locale: language });

    // Prefixes come from the active locale templates.
    const ignitionPrefix = locale.controls.coordinates.split('{{')[0];
    const runLabel = (id: string) => locale.status.runId.replace('{{id}}', id);

    async function open(page: Page): Promise<void> {
      await page.goto('/map');
      // The landscape list has loaded and the map has centred on the tile.
      await expect(page.getByLabel(locale.controls.landscape)).toHaveValue('synthetic-01');
    }

    async function chooseIgnition(page: Page): Promise<void> {
      await page.getByRole('application', { name: locale.map.label }).click();
      await expect(page.getByText(ignitionPrefix, { exact: false })).toBeVisible();
    }

    async function horizontalOverflow(page: Page): Promise<number> {
      return page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      );
    }

    const overlay = (page: Page) => page.locator('.probability-image');
    const legend = (page: Page) => page.getByRole('img', { name: locale.overlay.legend });
    const runButton = (page: Page) => page.getByRole('button', { name: locale.controls.run });

    test('success: click, set wind, run, then the overlay and legend appear', async ({ page }) => {
      const api = await mockApi(page);
      await open(page);
      // The tile's extent is drawn from the API bounds (T-018).
      await expect(page.locator('.landscape-extent')).toHaveCount(1);
      await chooseIgnition(page);
      await page.getByLabel(locale.controls.speed).fill('6');
      await page.getByLabel(locale.controls.direction).fill('90');
      await runButton(page).click();

      await expect(page.getByText(locale.status.succeeded, { exact: true })).toBeVisible();
      await expect(page.getByText(runLabel('e2e_1'))).toBeVisible();
      await expect(overlay(page)).toBeVisible();
      // The fixture is a 64 x 64 raster; the overlay canvas has that size.
      await expect(overlay(page)).toHaveJSProperty('width', 64);
      await expect(legend(page)).toBeVisible();
      await expect(page.getByRole('slider', { name: locale.overlay.opacity })).toBeVisible();

      expect(api.submitted).toHaveLength(1);
      expect(api.submitted[0]).toMatchObject({
        landscape_id: 'synthetic-01',
        wind: { speed_ms: 6, toward_deg: 90 },
        ensemble_size: 500,
      });
      expect(api.states).toEqual(['running', 'succeeded']);
    });

    test('simulated time: hours and minutes are sent as horizon_min, never max_steps', async ({
      page,
    }) => {
      const api = await mockApi(page);
      await open(page);
      const hours = page.getByLabel(locale.controls.hours, { exact: true });
      const minutes = page.getByLabel(locale.controls.minutes, { exact: true });
      // One hour by default; the landscape's 6 s step makes it 600 steps.
      await expect(hours).toHaveValue('1');
      await expect(minutes).toHaveValue('0');
      await expect(page.locator('.duration .field-note')).toContainText('600');
      await hours.fill('2');
      await minutes.fill('30');
      // 150 minutes at 6 s are 1,500 steps: over 1,000, so the long-run note shows.
      await expect(page.locator('.duration .field-note')).toContainText(/1[,\s\u00a0]?500/);
      await expect(page.locator('.duration .field-note')).toContainText(
        locale.controls.durationLongNote,
      );
      await chooseIgnition(page);
      await runButton(page).click();
      await expect(page.getByText(locale.status.succeeded, { exact: true })).toBeVisible();
      expect(api.submitted[0]).toMatchObject({ horizon_min: 150 });
      expect(api.submitted[0]).not.toHaveProperty('max_steps');
    });

    test('simulated time: more than the cap cannot be sent', async ({ page }) => {
      const api = await mockApi(page);
      await open(page);
      await page.getByLabel(locale.controls.hours, { exact: true }).fill('12');
      await page.getByLabel(locale.controls.minutes, { exact: true }).fill('1');
      await chooseIgnition(page);
      await expect(page.locator('.duration .validation')).toBeVisible();
      // Each field is valid alone; together they exceed the cap, and both say so.
      const message = locale.controls.invalidDuration.split('{{')[0].trim();
      for (const label of [locale.controls.hours, locale.controls.minutes]) {
        const field = page.getByLabel(label, { exact: true });
        await expect(field).toHaveAttribute('aria-invalid', 'true');
        await expect(field).toHaveAccessibleDescription(new RegExp(message));
      }
      await expect(page.locator('#duration-note')).toHaveAttribute('aria-live', 'polite');
      await expect(runButton(page)).toBeDisabled();
      expect(api.submitted).toHaveLength(0);
    });

    test('error: ignition outside the landscape shows a translated message and no overlay', async ({
      page,
    }) => {
      const api = await mockApi(page, { submitError: 'ignition_outside_landscape' });
      await open(page);
      await chooseIgnition(page);
      await runButton(page).click();

      await expect(page.getByRole('alert')).toHaveText(locale.errors.ignition_outside_landscape);
      await expect(runButton(page)).toBeEnabled();
      await expect(overlay(page)).toHaveCount(0);
      await expect(legend(page)).toHaveCount(0);
      expect(api.submitted).toHaveLength(1);
      expect(api.states).toEqual([]);
    });

    test('outside map click blocks submission, then an inside ignition clears the message', async ({
      page,
    }) => {
      const api = await mockApi(page);
      await open(page);
      const map = page.getByRole('application', { name: locale.map.label });
      const extent = page.locator('.landscape-extent');
      await expect(extent).toBeVisible();
      const mapBox = await map.boundingBox();
      const extentBox = await extent.boundingBox();
      if (!mapBox || !extentBox) throw new Error('Map and landscape extent must be laid out');
      // Pick a real map pixel near its edge, outside the rectangle's rendered bounds.
      const candidates = [
        { x: mapBox.x + mapBox.width - 12, y: mapBox.y + mapBox.height / 2 },
        { x: mapBox.x + 12, y: mapBox.y + mapBox.height / 2 },
        { x: mapBox.x + mapBox.width / 2, y: mapBox.y + 12 },
        { x: mapBox.x + mapBox.width / 2, y: mapBox.y + mapBox.height - 12 },
      ];
      const outside = candidates.find(
        ({ x, y }) =>
          x < extentBox.x ||
          x > extentBox.x + extentBox.width ||
          y < extentBox.y ||
          y > extentBox.y + extentBox.height,
      );
      if (!outside) throw new Error('Expected a visible map pixel outside the landscape');
      await map.click({ position: { x: outside.x - mapBox.x, y: outside.y - mapBox.y } });

      await expect(page.getByRole('alert')).toHaveText(locale.errors.ignition_outside_landscape);
      await expect(runButton(page)).toBeDisabled();
      await expect(page.locator('.ignition-marker')).toHaveCount(0);
      expect(api.submitted).toHaveLength(0);
      expect(api.states).toEqual([]);

      await chooseIgnition(page);
      await expect(page.getByRole('alert')).toHaveCount(0);
      await expect(page.locator('.ignition-marker')).toHaveCount(1);
      await expect(runButton(page)).toBeEnabled();
      await runButton(page).click();
      await expect(overlay(page)).toBeVisible();
      expect(api.submitted).toHaveLength(1);
    });

    test.describe('layout at 360 px', () => {
      test.use({ viewport: { width: 360, height: 780 } });

      test('no horizontal scroll and every control is reachable', async ({ page }) => {
        await mockApi(page);
        await open(page);
        expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);

        for (const control of [
          page.getByLabel(locale.controls.landscape),
          page.getByLabel(locale.controls.speed),
          page.getByLabel(locale.controls.direction),
          runButton(page),
        ]) {
          await control.scrollIntoViewIfNeeded();
          await expect(control).toBeInViewport();
        }

        await page.getByRole('application', { name: locale.map.label }).scrollIntoViewIfNeeded();
        await chooseIgnition(page);
        await runButton(page).click();
        await expect(legend(page)).toBeVisible();
        await expect(overlay(page)).toBeVisible();
        // The result panel and the footer must not widen the page either.
        expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
        await page.screenshot({ path: test.info().outputPath('mobile.png'), fullPage: true });
      });
    });
  });
}
