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
            origin: { lat: 41.87, lon: 23.05 },
            bounds: { south: 41.852752, west: 23.05, north: 41.87, east: 23.073162 },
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
  await expect(page.locator('img.probability-image')).toBeVisible();
}
