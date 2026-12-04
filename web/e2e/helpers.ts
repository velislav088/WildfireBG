// SPDX-License-Identifier: GPL-3.0-or-later
// Shared steps for the redesign v2 flows (command menu, undo, phone sheet).
import { expect, type Page } from '@playwright/test';
import en from '../src/i18n/locales/en/common.json' with { type: 'json' };
import { landscape } from './mockApi';

export type Locale = typeof en;

/** Serves a second landscape (Kresna) next to the mock's synthetic one. */
export async function twoLandscapes(page: Page): Promise<void> {
  // Registered after mockApi, so it takes precedence for this one path.
  await page.route(/\/v1\/landscapes$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        items: [
          landscape,
          {
            ...landscape,
            id: 'kresna',
            name: 'Kresna Gorge',
            // The real grid (512 x 512 cells of 30 m in UTM 34N), so the baked relief and its
            // assumed 2017 ignition point fall inside it (T-088).
            rows: 512,
            cols: 512,
            origin: { lat: 41.870869, lon: 23.059604 },
            bounds: { south: 41.72916, west: 23.055179, north: 41.870869, east: 23.244562 },
          },
        ],
      }),
    }),
  );
}

export async function open(page: Page, locale: Locale): Promise<void> {
  await page.goto('/map');
  await expect(page.getByLabel(locale.controls.landscape)).toHaveValue('synthetic-01');
}

export async function runToResult(page: Page, locale: Locale): Promise<void> {
  await page.getByRole('application', { name: locale.map.label }).click();
  await page.getByRole('button', { name: locale.controls.run }).click();
  await expect(page.locator('.probability-image')).toBeVisible();
}
