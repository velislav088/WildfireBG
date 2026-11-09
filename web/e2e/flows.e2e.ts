// SPDX-License-Identifier: GPL-3.0-or-later
// End-to-end flows of T-009 (WIL-27): success, documented error, and the 360 px layout.
// Selectors use roles and labels; visible text comes from the English locale file.
import { expect, test, type Page } from '@playwright/test';
import en from '../src/i18n/locales/en/common.json' with { type: 'json' };
import { mockApi } from './mockApi';

// "Ignition: " and "Run " in English, taken from the templates so the tests follow the locale.
const ignitionPrefix = en.controls.coordinates.split('{{')[0];
const runLabel = (id: string) => en.status.runId.replace('{{id}}', id);

async function open(page: Page): Promise<void> {
  await page.goto('/');
  // The landscape list has loaded and the map has centred on the tile.
  await expect(page.getByLabel(en.controls.landscape)).toHaveValue('synthetic-01');
}

async function chooseIgnition(page: Page): Promise<void> {
  await page.getByRole('application', { name: en.map.label }).click();
  await expect(page.getByText(ignitionPrefix, { exact: false })).toBeVisible();
}

async function horizontalOverflow(page: Page): Promise<number> {
  return page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
}

const overlay = (page: Page) => page.locator('img.probability-image');
const legend = (page: Page) => page.getByRole('img', { name: en.overlay.legend });
const runButton = (page: Page) => page.getByRole('button', { name: en.controls.run });

test('success: click, set wind, run, then the overlay and legend appear', async ({ page }) => {
  const api = await mockApi(page);
  await open(page);
  await chooseIgnition(page);
  await page.getByLabel(en.controls.speed).fill('6');
  await page.getByLabel(en.controls.direction).fill('90');
  await runButton(page).click();

  await expect(page.getByText(en.status.succeeded, { exact: true })).toBeVisible();
  await expect(page.getByText(runLabel('run_e2e_1'))).toBeVisible();
  await expect(overlay(page)).toBeVisible();
  // The fixture is a 64 x 64 raster; the decoded image must have loaded at that size.
  await expect(overlay(page)).toHaveJSProperty('naturalWidth', 64);
  await expect(legend(page)).toBeVisible();
  await expect(page.getByRole('slider', { name: en.overlay.opacity })).toBeVisible();

  expect(api.submitted).toHaveLength(1);
  expect(api.submitted[0]).toMatchObject({
    landscape_id: 'synthetic-01',
    wind: { speed_ms: 6, toward_deg: 90 },
    ensemble_size: 500,
  });
  expect(api.states).toEqual(['running', 'succeeded']);
});

test('error: ignition outside the landscape shows a translated message and no overlay', async ({
  page,
}) => {
  const api = await mockApi(page, { submitError: 'ignition_outside_landscape' });
  await open(page);
  await chooseIgnition(page);
  await runButton(page).click();

  await expect(page.getByRole('alert')).toHaveText(en.errors.ignition_outside_landscape);
  await expect(runButton(page)).toBeEnabled();
  await expect(overlay(page)).toHaveCount(0);
  await expect(legend(page)).toHaveCount(0);
  expect(api.submitted).toHaveLength(1);
  expect(api.states).toEqual([]);
});

test.describe('layout at 360 px', () => {
  test.use({ viewport: { width: 360, height: 780 } });

  test('no horizontal scroll and every control is reachable', async ({ page }) => {
    await mockApi(page);
    await open(page);
    expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);

    for (const control of [
      page.getByLabel(en.controls.landscape),
      page.getByLabel(en.controls.speed),
      page.getByLabel(en.controls.direction),
      runButton(page),
    ]) {
      await control.scrollIntoViewIfNeeded();
      await expect(control).toBeInViewport();
    }

    await page.getByRole('application', { name: en.map.label }).scrollIntoViewIfNeeded();
    await chooseIgnition(page);
    await runButton(page).click();
    await expect(legend(page)).toBeVisible();
    await expect(overlay(page)).toBeVisible();
    // The result panel and the footer must not widen the page either.
    expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
  });
});
