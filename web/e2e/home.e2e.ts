// SPDX-License-Identifier: GPL-3.0-or-later
// Home page (T-058): it opens first, in both languages and both themes, passes axe, fits a
// phone, never loads the map, and leads to the map, which still works on a direct link.
import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import en from '../src/i18n/locales/en/common.json' with { type: 'json' };
import bg from '../src/i18n/locales/bg/common.json' with { type: 'json' };
import enHome from '../src/i18n/locales/en/home.json' with { type: 'json' };
import bgHome from '../src/i18n/locales/bg/home.json' with { type: 'json' };
import { mockApi } from './mockApi';

for (const [language, home] of [
  ['en', enHome],
  ['bg', bgHome],
] as const) {
  for (const scheme of ['light', 'dark'] as const) {
    for (const viewport of [
      { width: 1280, height: 800 },
      { width: 360, height: 780 },
    ]) {
      test.describe(`home ${language} ${scheme} ${viewport.width}px`, () => {
        test.use({ locale: language, colorScheme: scheme, viewport });

        test('shows the project, the disclaimer and the map link, and passes axe', async ({
          page,
        }) => {
          await mockApi(page);
          await page.goto('/');
          await expect(page.getByRole('heading', { level: 1 })).toHaveText(home.home.title);
          await expect(page.getByText(home.home.disclaimer)).toBeInViewport();
          await expect(page.getByRole('link', { name: home.home.open })).toBeVisible();
          expect(
            await page.evaluate(() => document.documentElement.scrollWidth - innerWidth),
          ).toBeLessThanOrEqual(0);
          const results = await new AxeBuilder({ page }).analyze();
          expect(results.violations).toEqual([]);
        });
      });
    }
  }
}

test.describe('navigation', () => {
  test.use({ locale: 'en', viewport: { width: 1280, height: 800 } });

  test('the home page never loads the map, and the link opens it', async ({ page }) => {
    await mockApi(page);
    const requested: string[] = [];
    page.on('request', (request) => requested.push(request.url()));
    await page.goto('/');
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    await page.waitForLoadState('networkidle');
    expect(
      requested.some((url) => /tile\.openstreetmap|\/assets\/(App|decoder|lerc)-/.test(url)),
    ).toBe(false);
    await page.getByRole('link', { name: enHome.home.open }).click();
    await expect(page).toHaveURL(/\/map$/);
    await expect(page.getByLabel(en.controls.landscape)).toHaveValue('synthetic-01');
    await page.goBack();
    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(enHome.home.title);
  });

  test('a direct link and a reload work on the map, and the language survives', async ({
    page,
  }) => {
    await mockApi(page);
    await page.goto('/map');
    await expect(page.getByLabel(en.controls.landscape)).toHaveValue('synthetic-01');
    await page.reload();
    await expect(page.getByLabel(en.controls.landscape)).toHaveValue('synthetic-01');
    await page.goto('/');
    await page.getByLabel(en.language.label).selectOption('bg');
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(bgHome.home.title);
    await page.getByRole('link', { name: bgHome.home.open }).click();
    await expect(page.getByLabel(bg.controls.landscape)).toHaveValue('synthetic-01');
  });
});
