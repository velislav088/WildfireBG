// SPDX-License-Identifier: GPL-3.0-or-later
// Layout regressions found in review (T-057): the educational note stays on screen on a phone,
// and the keyboard ignition point, the crosshair and the framing share one centre.
import { expect, test } from '@playwright/test';
import en from '../src/i18n/locales/en/common.json' with { type: 'json' };
import { landscape, mockApi } from './mockApi';

test.describe('phone: the educational note stays on screen', () => {
  test.use({ locale: 'en', viewport: { width: 360, height: 780 } });

  test('after a result, with the sheet open and with it collapsed', async ({ page }) => {
    await mockApi(page);
    await page.goto('/map');
    await expect(page.getByLabel(en.controls.landscape)).toHaveValue('synthetic-01');
    await page.getByRole('application', { name: en.map.label }).click();
    await page.getByRole('button', { name: en.controls.run }).click();
    await expect(page.locator('img.probability-image')).toBeVisible();
    const note = page.locator('.map-notice');
    await expect(note).toBeVisible();
    // The phone page scrolls with the sheet; look at the map, as a person would.
    await page.evaluate(() => window.scrollTo(0, 0));
    await expect(note).toBeInViewport({ ratio: 1 });
    const box = (await note.boundingBox())!;
    expect(box.x).toBeGreaterThanOrEqual(0);
    expect(box.x + box.width).toBeLessThanOrEqual(360);
    await page.getByRole('button', { name: en.controls.hideSheet }).click();
    await expect(page.locator('.sheet-body')).toHaveJSProperty('inert', true);
    await page.evaluate(() => window.scrollTo(0, 0));
    await expect(note).toBeInViewport({ ratio: 1 });
  });
});

for (const width of [780, 900, 1280]) {
  test.describe(`${width} px: one centre for framing, crosshair and keyboard`, () => {
    test.use({ locale: 'en', viewport: { width, height: 800 } });

    test('Enter chooses a point inside the landscape, at the crosshair', async ({ page }) => {
      await mockApi(page);
      await page.goto('/map');
      await expect(page.getByLabel(en.controls.landscape)).toHaveValue('synthetic-01');
      const map = page.getByRole('application', { name: en.map.label });
      await expect(page.locator('.leaflet-tile-pane')).toBeAttached();
      await map.focus();

      // The crosshair is in the part of the map the panel leaves free.
      const panel = (await page.locator('.panel').boundingBox())!;
      const crosshair = await map.evaluate((element) => {
        const style = getComputedStyle(element, '::after');
        return { left: parseFloat(style.left), width: parseFloat(style.width) };
      });
      expect(crosshair.left - crosshair.width / 2).toBeGreaterThanOrEqual(panel.x + panel.width);

      // Enter chooses a point inside the landscape: no outside-landscape warning, and the
      // coordinates read back lie within the landscape's bounds.
      await page.keyboard.press('Enter');
      await expect(page.locator('.coordinates.has-point')).toBeVisible();
      const bounds = landscape.bounds!;
      const [lat, lon] = (await page.locator('.coordinates').innerText())
        .match(/-?\d+\.\d+/g)!
        .map(Number);
      expect(lat).toBeGreaterThan(bounds.south);
      expect(lat).toBeLessThan(bounds.north);
      expect(lon).toBeGreaterThan(bounds.west);
      expect(lon).toBeLessThan(bounds.east);
      await expect(page.locator('.error')).toHaveCount(0);
    });
  });
}

test.describe('phone: the keyboard crosshair is on the map', () => {
  test.use({ locale: 'en', viewport: { width: 360, height: 780 } });

  test('it lies fully inside the map and Enter chooses the point under it', async ({ page }) => {
    await mockApi(page);
    await page.goto('/map');
    await expect(page.getByLabel(en.controls.landscape)).toHaveValue('synthetic-01');
    const map = page.getByRole('application', { name: en.map.label });
    await expect(page.locator('.leaflet-tile-pane')).toBeAttached();
    await map.focus();
    const mapBox = (await map.boundingBox())!;
    const crosshair = await map.evaluate((element) => {
      const style = getComputedStyle(element, '::after');
      return { left: parseFloat(style.left), width: parseFloat(style.width) };
    });
    expect(crosshair.left - crosshair.width / 2).toBeGreaterThanOrEqual(0);
    expect(crosshair.left + crosshair.width / 2).toBeLessThanOrEqual(mapBox.width);
    // The crosshair marks the centre of the whole map, which is where Enter chooses.
    expect(crosshair.left).toBeCloseTo(mapBox.width / 2, 0);
    await page.keyboard.press('Enter');
    await expect(page.locator('.coordinates.has-point')).toBeVisible();
    await expect(page.locator('.error')).toHaveCount(0);
  });
});

test.describe('crossing the phone and desktop breakpoint reframes the landscape', () => {
  test.use({ locale: 'en' });

  for (const [from, to] of [
    [
      { width: 780, height: 800 },
      { width: 360, height: 780 },
    ],
    [
      { width: 360, height: 780 },
      { width: 1280, height: 800 },
    ],
  ] as const) {
    test(`${from.width} px to ${to.width} px: Enter still chooses a point inside the landscape`, async ({
      page,
    }) => {
      await page.setViewportSize(from);
      await mockApi(page);
      await page.goto('/map');
      await expect(page.getByLabel(en.controls.landscape)).toHaveValue('synthetic-01');
      const map = page.getByRole('application', { name: en.map.label });
      await expect(page.locator('.leaflet-tile-pane')).toBeAttached();
      await map.focus();
      await page.keyboard.press('Enter');
      await expect(page.locator('.coordinates.has-point')).toBeVisible();

      await page.setViewportSize(to);
      // Leaflet measures the container after the window resize event, so an Enter pressed in the
      // same instant can still use the old size. A person never presses that fast; the test keeps
      // choosing until the layout has settled, and fails if it never produces a point in range.
      const bounds = landscape.bounds!;
      await expect
        .poll(
          async () => {
            await map.focus();
            await page.keyboard.press('Enter');
            if ((await page.locator('.error').count()) > 0) return false;
            const [lat, lon] = (await page.locator('.coordinates').innerText())
              .match(/-?\d+\.\d+/g)!
              .map(Number);
            return (
              lat > bounds.south && lat < bounds.north && lon > bounds.west && lon < bounds.east
            );
          },
          { timeout: 10_000 },
        )
        .toBe(true);
      await expect(page.locator('.error')).toHaveCount(0);
    });
  }
});
