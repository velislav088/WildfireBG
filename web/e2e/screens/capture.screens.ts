// SPDX-License-Identifier: GPL-3.0-or-later
// Captures the app in each state at desktop and phone size, light and dark (T-041).
// Real OpenStreetMap tiles are loaded so the screenshots show the map as a user sees it.
import { mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { expect, test, type Page } from '@playwright/test';
import en from '../../src/i18n/locales/en/common.json' with { type: 'json' };
import { mockApi } from '../mockApi';

const dir = process.env.SHOTS_DIR ?? 'redesign-v2';
const out = fileURLToPath(new URL(`../../../docs/demo/screenshots/${dir}/`, import.meta.url));
const prefix = process.env.SHOTS_PREFIX ?? 'after';
mkdirSync(out, { recursive: true });

const sizes = [
  { name: 'desktop', width: 1280, height: 800 },
  { name: 'phone', width: 360, height: 780 },
] as const;
const schemes = ['light', 'dark'] as const;

async function realTiles(page: Page): Promise<void> {
  // Registered after mockApi, so it takes precedence and lets tile requests reach the network.
  await page.route(/^https:\/\/[a-c]\.tile\.openstreetmap\.org\//, (route) => route.continue());
}

async function open(page: Page, options: Parameters<typeof mockApi>[1] = {}): Promise<void> {
  await mockApi(page, options);
  await realTiles(page);
  await page.goto('/map');
  await expect(page.getByLabel(en.controls.landscape)).toHaveValue('synthetic-01');
}

async function ignite(page: Page): Promise<void> {
  await page.getByRole('application', { name: en.map.label }).click();
  await expect(
    page.getByText(en.controls.coordinates.split('{{')[0], { exact: false }),
  ).toBeVisible();
}

// Phone captures are full-page, so the map and the sheet below it are both visible.
async function shoot(page: Page, file: string): Promise<void> {
  await page.waitForLoadState('networkidle').catch(() => undefined);
  await page.waitForTimeout(400);
  const phone = (page.viewportSize()?.width ?? 1280) < 761;
  await page.screenshot({ path: `${out}${prefix}-${file}.png`, fullPage: phone });
}

for (const size of sizes) {
  for (const scheme of schemes) {
    test.describe(`${size.name} ${scheme}`, () => {
      test.use({
        locale: 'en',
        colorScheme: scheme,
        viewport: { width: size.width, height: size.height },
      });
      const tag = `${size.name}-${scheme}`;

      test('empty', async ({ page }) => {
        await open(page);
        await shoot(page, `${tag}-1-empty`);
      });

      test('running', async ({ page }) => {
        await open(page);
        // Keep the run in "running" so the progress state can be captured.
        await page.route(/\/v1\/runs\/run_e2e_1$/, (route) =>
          route.fulfill({
            status: 200,
            contentType: 'application/json',
            body: JSON.stringify({ id: 'run_e2e_1', state: 'running', seed: 42 }),
          }),
        );
        await ignite(page);
        await page.getByRole('button', { name: en.controls.run }).click();
        await expect(page.getByText(en.status.running, { exact: true })).toBeVisible();
        await shoot(page, `${tag}-2-running`);
      });

      test('result', async ({ page }) => {
        await open(page);
        await ignite(page);
        await page.getByRole('button', { name: en.controls.run }).click();
        await expect(page.locator('img.probability-image')).toBeVisible();
        await shoot(page, `${tag}-3-result`);
      });

      // States added in redesign v2; they do not exist in the "before" build.
      test('command menu', async ({ page }) => {
        test.skip(prefix === 'before', 'not in the before build');
        await open(page);
        await page.getByRole('button', { name: en.commands.open }).click();
        await expect(page.getByRole('dialog', { name: en.commands.title })).toBeVisible();
        await shoot(page, `${tag}-5-commands`);
      });

      test('undo toast', async ({ page }) => {
        test.skip(prefix === 'before', 'not in the before build');
        await open(page);
        await ignite(page);
        await page.getByRole('button', { name: en.controls.run }).click();
        await expect(page.locator('img.probability-image')).toBeVisible();
        await page.getByRole('button', { name: en.controls.clear }).click();
        await expect(page.getByText(en.undo.cleared)).toBeVisible();
        await shoot(page, `${tag}-6-undo`);
      });

      test('sheet hidden', async ({ page }) => {
        test.skip(prefix === 'before' || size.name !== 'phone', 'phone sheet, after only');
        await open(page);
        await page.getByRole('button', { name: en.controls.hideSheet }).click();
        await expect(page.getByLabel(en.controls.landscape)).not.toBeInViewport();
        await shoot(page, `${tag}-7-sheet-hidden`);
      });

      test('error', async ({ page }) => {
        await open(page, { submitError: 'ignition_not_burnable' });
        await ignite(page);
        await page.getByRole('button', { name: en.controls.run }).click();
        await expect(page.getByRole('alert')).toBeVisible();
        await shoot(page, `${tag}-4-error`);
      });
    });
  }
}
