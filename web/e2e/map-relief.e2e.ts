// SPDX-License-Identifier: GPL-3.0-or-later
// The relief on the map page (T-088): Kresna shows the terrain in 3D where WebGL is there and the
// flat map where it is not; the switch goes between the two, the assumed 2017 ignition point can be
// chosen, and a run's result is shown on whichever view is on. A landscape without a baked relief
// keeps the flat map and no switch.
import { expect, test } from '@playwright/test';
import en from '../src/i18n/locales/en/common.json' with { type: 'json' };
import { mockApi } from './mockApi';
import { open, twoLandscapes } from './helpers';

test.use({ locale: 'en', viewport: { width: 1280, height: 800 } });

test('Kresna shows the relief, switches to the map, and runs from the 2017 point', async ({
  page,
}) => {
  // Software WebGL in a headless browser is slow.
  test.setTimeout(60_000);
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  const api = await mockApi(page);
  await twoLandscapes(page);
  await open(page, en);

  // The synthetic landscape has no baked relief: the flat map, no switch.
  await expect(page.getByRole('application', { name: en.map.label })).toBeVisible();
  await expect(page.getByRole('group', { name: en.relief.switch })).toHaveCount(0);

  await page.getByLabel(en.controls.landscape).selectOption('kresna');
  const relief = page.locator('.map-relief');
  const map = page.getByRole('application', { name: en.map.label });
  // Either the relief is drawn, or without WebGL the page went back to the flat map.
  await expect(relief.or(map)).toBeVisible();
  const has3d = (await relief.count()) > 0;
  if (has3d) {
    await expect(relief).toHaveAttribute('data-mode', '3d');
    // The relief stays inside the stage and the page does not grow under it.
    const box = (await relief.boundingBox())!;
    expect(box.y + box.height).toBeLessThanOrEqual(800 + 1);
    const switcher = page.getByRole('group', { name: en.relief.switch });
    await switcher.getByRole('button', { name: en.relief.flat }).click();
    await expect(map).toBeVisible();
    await expect(relief).toHaveCount(0);
    await switcher.getByRole('button', { name: en.relief.relief }).click();
    await expect(relief).toHaveAttribute('data-mode', '3d');
  }

  await page.getByRole('button', { name: en.relief.use2017 }).click();
  await expect(page.locator('.coordinates.has-point')).toBeVisible();
  await page.getByRole('button', { name: en.controls.run }).click();
  await expect(page.getByText(en.status.succeeded, { exact: true })).toBeVisible();
  expect(api.submitted[0]).toMatchObject({ landscape_id: 'kresna' });
  expect(errors).toEqual([]);
});
