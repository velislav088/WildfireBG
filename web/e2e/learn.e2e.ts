// SPDX-License-Identifier: GPL-3.0-or-later
// The reading pages (T-067, WIL-113): guide, how it works, method and validation. Each in both
// languages and themes on a phone (fit, 44 px targets, axe), heading order, the skip link,
// navigation from the home page, the map's command menu and between the pages, and that the
// home and map pages never request their chunks (a production build, see playwright.config.ts).
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import en from '../src/i18n/locales/en/common.json' with { type: 'json' };
import enHome from '../src/i18n/locales/en/home.json' with { type: 'json' };
import enLearn from '../src/i18n/locales/en/learn.json' with { type: 'json' };
import enGuide from '../src/i18n/locales/en/guide.json' with { type: 'json' };
import bgGuide from '../src/i18n/locales/bg/guide.json' with { type: 'json' };
import enHow from '../src/i18n/locales/en/how.json' with { type: 'json' };
import bgHow from '../src/i18n/locales/bg/how.json' with { type: 'json' };
import enMethod from '../src/i18n/locales/en/method.json' with { type: 'json' };
import bgMethod from '../src/i18n/locales/bg/method.json' with { type: 'json' };
import { mockApi } from './mockApi';

const PAGES = [
  { path: '/guide', en: enGuide.guide.title, bg: bgGuide.guide.title },
  { path: '/how-it-works', en: enHow.how.title, bg: bgHow.how.title },
  { path: '/method', en: enMethod.method.title, bg: bgMethod.method.title },
] as const;

const CHUNKS = /\/assets\/(Learn|Guide|HowItWorks|Method)-[^/]*\.js/;

/** Every heading level follows the one before it by at most one, starting at h1. */
async function headingLevels(page: Page): Promise<number[]> {
  return page
    .locator('h1, h2, h3, h4, h5, h6')
    .evaluateAll((all) => all.map((heading) => Number(heading.tagName.slice(1))));
}

for (const language of ['en', 'bg'] as const) {
  for (const scheme of ['light', 'dark'] as const) {
    test.describe(`reading pages phone ${language} ${scheme}`, () => {
      test.use({ locale: language, colorScheme: scheme, viewport: { width: 360, height: 740 } });

      test('each page fits the screen, has large targets and passes axe', async ({ page }) => {
        for (const { path, ...titles } of PAGES) {
          await page.goto(path);
          await expect(page.getByRole('heading', { level: 1 })).toHaveText(titles[language]);
          await expect(page.locator('html')).toHaveAttribute('lang', language);
          expect(
            await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
            `${path} scrolls sideways`,
          ).toBe(true);
          const small: string[] = [];
          for (const target of await page.locator('main a, header a, button, select').all()) {
            const box = await target.boundingBox();
            if (box && box.height < 44) {
              small.push(`${await target.evaluate((e) => e.outerHTML.slice(0, 80))} ${box.height}`);
            }
          }
          expect(small, `${path} has small targets`).toEqual([]);
          const results = await new AxeBuilder({ page }).analyze();
          await test.info().attach(`axe-${path.slice(1)}`, {
            body: JSON.stringify(results, null, 2),
            contentType: 'application/json',
          });
          expect(results.violations, `${path} axe`).toEqual([]);
        }
      });
    });
  }
}

test.describe('reading pages on a wide screen', () => {
  test.use({ locale: 'en', viewport: { width: 1280, height: 800 } });

  test('headings are in order and each page has one banner, nav and main', async ({ page }) => {
    for (const { path } of PAGES) {
      await page.goto(path);
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
      const levels = await headingLevels(page);
      expect(levels[0]).toBe(1);
      expect(levels.filter((level) => level === 1)).toHaveLength(1);
      for (let index = 1; index < levels.length; index += 1) {
        expect(
          levels[index] - levels[index - 1],
          `${path} skips a heading level`,
        ).toBeLessThanOrEqual(1);
      }
      await expect(page.getByRole('banner')).toHaveCount(1);
      await expect(page.getByRole('main')).toHaveCount(1);
      await expect(page.getByRole('navigation', { name: enLearn.learn.navLabel })).toBeVisible();
      const results = await new AxeBuilder({ page }).analyze();
      expect(results.violations, `${path} axe`).toEqual([]);
    }
  });

  test('the skip link is the first stop and moves focus to the content', async ({ page }) => {
    await page.goto('/guide');
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    await page.keyboard.press('Tab');
    const skip = page.getByRole('link', { name: enLearn.learn.skip });
    await expect(skip).toBeFocused();
    await expect(skip).toBeInViewport();
    await page.keyboard.press('Enter');
    await expect(page.getByRole('main')).toBeFocused();
    await page.keyboard.press('Tab');
    // The next stop is inside the content, not back in the header.
    expect(await page.evaluate(() => document.activeElement?.closest('main') !== null)).toBe(true);
  });

  test('the home page links to each page, and the pages link to each other', async ({ page }) => {
    await mockApi(page);
    await page.goto('/');
    await page.evaluate(() => ((window as unknown as { marker: number }).marker = 1));
    await page.getByRole('link', { name: enHome.home.links.guide }).click();
    await expect(page).toHaveURL(/\/guide$/);
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(enGuide.guide.title);
    await expect(page).toHaveTitle(`${en.app.title}: ${enLearn.learn.pages.guide}`);
    const nav = page.getByRole('navigation', { name: enLearn.learn.navLabel });
    await expect(nav.getByRole('link', { name: enLearn.learn.pages.guide })).toHaveAttribute(
      'aria-current',
      'page',
    );
    await page
      .getByRole('navigation', { name: enLearn.learn.onwardLabel })
      .getByRole('link', { name: new RegExp(enLearn.learn.pages.how) })
      .click();
    await expect(page).toHaveURL(/\/how-it-works$/);
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(enHow.how.title);
    await nav.getByRole('link', { name: enLearn.learn.pages.method }).click();
    await expect(page).toHaveURL(/\/method$/);
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(enMethod.method.title);
    await page.goBack();
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(enHow.how.title);
    await page.getByRole('link', { name: `${en.app.title}: ${enLearn.learn.homeLink}` }).click();
    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(enHome.home.title);
    expect(await page.evaluate(() => (window as unknown as { marker?: number }).marker)).toBe(1);
  });

  for (const [command, path, title] of [
    [en.commands.guide, '/guide', enGuide.guide.title],
    [en.commands.how, '/how-it-works', enHow.how.title],
    [en.commands.method, '/method', enMethod.method.title],
  ] as const) {
    test(`the map's command menu opens ${path}`, async ({ page }) => {
      await mockApi(page);
      await page.goto('/map');
      await expect(page.getByLabel(en.controls.landscape)).toHaveValue('synthetic-01');
      await page.keyboard.press('ControlOrMeta+k');
      const menu = page.getByRole('dialog', { name: en.commands.title });
      await expect(menu).toBeVisible();
      await page.getByRole('combobox', { name: en.commands.search }).fill(command);
      await expect(
        menu.getByRole('option', { name: `${en.commands.go} ${command}`, exact: true }),
      ).toBeVisible();
      await menu.getByRole('option', { name: `${en.commands.go} ${command}`, exact: true }).click();
      await expect(page).toHaveURL(new RegExp(`${path}$`));
      await expect(page.getByRole('heading', { level: 1 })).toHaveText(title);
    });
  }

  // The e2e server serves a production build, where each lazy part is its own file
  // (Learn-<hash>.js and one per page). The positive checks prove the naming holds.
  test('the home and map pages do not request the reading pages', async ({ page }) => {
    await mockApi(page);
    const requested: string[] = [];
    page.on('request', (request) => requested.push(request.url()));
    await page.goto('/');
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    await page.waitForLoadState('networkidle');
    await page.goto('/map');
    await expect(page.getByLabel(en.controls.landscape)).toHaveValue('synthetic-01');
    await page.waitForLoadState('networkidle');
    expect(requested.filter((url) => CHUNKS.test(url))).toEqual([]);
    await page.goto('/guide');
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(enGuide.guide.title);
    await page.waitForLoadState('networkidle');
    expect(requested.some((url) => /\/assets\/Learn-[^/]*\.js/.test(url))).toBe(true);
    expect(requested.some((url) => /\/assets\/Guide-[^/]*\.js/.test(url))).toBe(true);
    // Only the page that is open is loaded.
    expect(requested.some((url) => /\/assets\/(HowItWorks|Method)-[^/]*\.js/.test(url))).toBe(
      false,
    );
  });
});
