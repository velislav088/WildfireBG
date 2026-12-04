// SPDX-License-Identifier: GPL-3.0-or-later
// Home page (T-058): it opens first, in both languages and both themes, passes axe, fits a
// phone, never loads the map, and leads to the map, which still works on a direct link.
import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import en from '../src/i18n/locales/en/common.json' with { type: 'json' };
import bg from '../src/i18n/locales/bg/common.json' with { type: 'json' };
import enHome from '../src/i18n/locales/en/home.json' with { type: 'json' };
import bgHome from '../src/i18n/locales/bg/home.json' with { type: 'json' };
import enNotFound from '../src/i18n/locales/en/notFound.json' with { type: 'json' };
import bgNotFound from '../src/i18n/locales/bg/notFound.json' with { type: 'json' };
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

test.describe('home: the document language', () => {
  test.use({ viewport: { width: 1280, height: 800 } });

  test.describe('a direct load in Bulgarian', () => {
    test.use({ locale: 'bg' });
    test('is lang="bg"', async ({ page }) => {
      await mockApi(page);
      await page.goto('/');
      await expect(page.getByRole('heading', { level: 1 })).toHaveText(bgHome.home.title);
      await expect(page.locator('html')).toHaveAttribute('lang', 'bg');
    });
  });

  test.describe('switching and routes', () => {
    test.use({ locale: 'en' });
    test('follows a language switch and a route change without a reload', async ({ page }) => {
      await mockApi(page);
      await page.goto('/');
      await expect(page.locator('html')).toHaveAttribute('lang', 'en');
      await page.getByLabel(en.language.label).selectOption('bg');
      await expect(page.locator('html')).toHaveAttribute('lang', 'bg');
      await page.getByRole('link', { name: bgHome.home.open }).click();
      await expect(page.getByLabel(bg.controls.landscape)).toHaveValue('synthetic-01');
      await expect(page.locator('html')).toHaveAttribute('lang', 'bg');
      // Back to home without a reload, then English: the page must not keep the old language.
      await page.goBack();
      await expect(page.getByRole('heading', { level: 1 })).toHaveText(bgHome.home.title);
      await page.getByLabel(bg.language.label).selectOption('en');
      await expect(page.getByRole('heading', { level: 1 })).toHaveText(enHome.home.title);
      await expect(page.locator('html')).toHaveAttribute('lang', 'en');
    });
  });
});

// T-088 replaced the still and its ignition dot with the relief, which draws the ignition itself.
test.describe('home: the relief replaces the still and fits the figure', () => {
  test.use({ locale: 'en' });
  for (const width of [360, 760, 1280]) {
    test(`${width} px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 800 });
      await mockApi(page);
      await page.goto('/');
      const relief = page.locator('.home-figure .terrain');
      await expect(relief).toHaveAttribute('data-mode', /^(3d|flat)$/);
      await expect(page.locator('.terrain-poster')).toHaveCount(0);
      const figure = (await page.locator('.home-figure').boundingBox())!;
      const box = (await relief.boundingBox())!;
      expect(box.width).toBeGreaterThan(0);
      expect(box.x + box.width).toBeLessThanOrEqual(figure.x + figure.width + 1);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(
        true,
      );
    });
  }
});

test.describe('unknown address, page links and favicon (T-095)', () => {
  for (const [language, locale, notFound] of [
    ['en', en, enNotFound],
    ['bg', bg, bgNotFound],
  ] as const) {
    test.describe(language, () => {
      test.use({ locale: language, viewport: { width: 360, height: 780 } });
      test('an unknown path shows the not-found page, passes axe, and leads home', async ({
        page,
      }) => {
        await mockApi(page);
        await page.goto('/no-such-page');
        await expect(page.getByRole('heading', { level: 1 })).toHaveText(notFound.notFound.title);
        await expect(page).toHaveTitle(`${locale.app.title}: ${notFound.notFound.title}`);
        expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
        await page.getByRole('link', { name: notFound.notFound.home }).click();
        await expect(page).toHaveURL(/\/$/);
      });
    });
  }

  test.describe('map', () => {
    test.use({ locale: 'en', viewport: { width: 1280, height: 800 } });
    test('names itself in the tab and links to the reading pages without a reload', async ({
      page,
    }) => {
      await mockApi(page);
      await page.goto('/map');
      await expect(page.getByLabel(en.controls.landscape)).toHaveValue('synthetic-01');
      await expect(page).toHaveTitle(`${en.app.title}: ${en.app.map}`);
      const pages = page.getByRole('navigation', { name: en.app.pages });
      await expect(pages.getByRole('link')).toHaveCount(5);
      await pages.getByRole('link', { name: en.commands.home }).click();
      await expect(page).toHaveURL(/\/$/);
      await expect(page.getByRole('heading', { level: 1 })).toHaveText(enHome.home.title);
    });

    test('the favicon is the SVG brand mark', async ({ page, request }) => {
      await page.goto('/');
      await expect(page.locator('link[rel="icon"]')).toHaveAttribute('href', '/favicon.svg');
      const icon = await request.get('/favicon.svg');
      expect(icon.status()).toBe(200);
      expect(icon.headers()['content-type']).toContain('image/svg+xml');
    });
  });
});
