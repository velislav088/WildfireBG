// SPDX-License-Identifier: GPL-3.0-or-later
// The relief (T-088): the Kresna 2017 page in both languages and themes on a phone (fit, axe), its
// layer switches, the home page's replay, and that three.js is never part of a first screen. A
// headless browser may or may not have WebGL, so both the 3D view and the flat view are accepted;
// what is checked is that one of them is drawn and nothing breaks.
import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import enKresna from '../src/i18n/locales/en/kresna.json' with { type: 'json' };
import bgKresna from '../src/i18n/locales/bg/kresna.json' with { type: 'json' };
import enHome from '../src/i18n/locales/en/home.json' with { type: 'json' };
import { mockApi } from './mockApi';

const YEAR = '2017';
const TITLE = {
  en: enKresna.kresna.title.replace('{{year}}', YEAR),
  bg: bgKresna.kresna.title.replace('{{year}}', YEAR),
};

for (const language of ['en', 'bg'] as const) {
  for (const scheme of ['light', 'dark'] as const) {
    test.describe(`Kresna page phone ${language} ${scheme}`, () => {
      test.use({ locale: language, colorScheme: scheme, viewport: { width: 360, height: 740 } });

      test('fits the screen, draws the relief and passes axe', async ({ page }) => {
        // Software WebGL in a headless browser is slow, and axe walks the whole page.
        test.setTimeout(60_000);
        await page.goto('/kresna');
        await expect(page.getByRole('heading', { level: 1 })).toHaveText(TITLE[language]);
        await expect(page.locator('.terrain')).toHaveAttribute('data-mode', /^(3d|flat)$/);
        expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(
          true,
        );
        const results = await new AxeBuilder({ page }).analyze();
        expect(results.violations.map((v) => v.id)).toEqual([]);
      });
    });
  }
}

test('the layer switches turn the prediction and the scar off and on', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto('/kresna');
  await expect(page.locator('.terrain')).toHaveAttribute('data-mode', /^(3d|flat)$/);
  const prediction = page.getByRole('checkbox', { name: enKresna.kresna.figure.prediction });
  const scar = page.getByRole('checkbox', {
    name: enKresna.kresna.figure.scar.replace('{{year}}', YEAR),
  });
  await prediction.uncheck();
  await scar.uncheck();
  await expect(prediction).not.toBeChecked();
  await prediction.check();
  await scar.check();
  await expect(scar).toBeChecked();
  expect(errors).toEqual([]);
});

test('the home page replays the run and never loads three.js before the relief', async ({
  page,
}) => {
  await mockApi(page);
  const scripts: string[] = [];
  page.on('request', (r) => {
    if (r.resourceType() === 'script') scripts.push(r.url());
  });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/');
  // The still is the first paint; the relief replaces it.
  await expect(page.locator('.terrain')).toHaveAttribute('data-mode', /^(3d|flat)$/);
  const slider = page.getByRole('slider', { name: enHome.home.figure.time });
  // Reduced motion: no autoplay, the whole result is shown.
  await expect(slider).toHaveValue('1800');
  await slider.fill('100');
  await expect(slider).toHaveValue('100');
  await page.getByRole('button', { name: enHome.home.figure.play }).click();
  await expect(page.getByRole('button', { name: enHome.home.figure.pause })).toBeVisible();
  const mode = await page.locator('.terrain').getAttribute('data-mode');
  const three = scripts.filter((url) => /\/assets\/TerrainView-[^/]*\.js/.test(url));
  expect(three.length).toBe(mode === '3d' ? 1 : 0);
});

test('a relief that cannot load leaves a sentence, not a blank figure', async ({ page }) => {
  await page.route('**/terrain/kresna/**', (route) => route.fulfill({ status: 404 }));
  await page.goto('/kresna');
  await expect(page.locator('.terrain')).toHaveAttribute('data-mode', 'poster');
  await expect(page.locator('.terrain-fallback')).toHaveText(enKresna.kresna.figure.fallback);
});
