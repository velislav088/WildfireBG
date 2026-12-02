// SPDX-License-Identifier: GPL-3.0-or-later
// The wind compass, the wind arrow and "use the current wind here" (T-035). Open-Meteo is answered
// by page.route in each test; nothing here reaches the real service.
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import en from '../src/i18n/locales/en/common.json' with { type: 'json' };
import bg from '../src/i18n/locales/bg/common.json' with { type: 'json' };
import enWind from '../src/i18n/locales/en/wind.json' with { type: 'json' };
import bgWind from '../src/i18n/locales/bg/wind.json' with { type: 'json' };
import { mockApi } from './mockApi';

const OPEN_METEO = /^https:\/\/api\.open-meteo\.com\/v1\/forecast/;

async function weather(page: Page, speed: number, from: number): Promise<string[]> {
  const urls: string[] = [];
  await page.route(OPEN_METEO, (route) => {
    urls.push(route.request().url());
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      headers: { 'access-control-allow-origin': '*' },
      body: JSON.stringify({ current: { wind_speed_10m: speed, wind_direction_10m: from } }),
    });
  });
  return urls;
}

async function noViolations(page: Page): Promise<void> {
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations).toEqual([]);
}

for (const [language, locale, text] of [
  ['en', en, enWind],
  ['bg', bg, bgWind],
] as const) {
  const w = text.wind;
  const preset = (page: Page, name: keyof typeof text.wind.names, degrees: number) =>
    page.getByRole('radio', { name: `${w.names[name]}, ${degrees}°`, exact: true });
  const dial = (page: Page) => page.getByRole('slider', { name: w.label });
  const direction = (page: Page) => page.getByLabel(locale.controls.direction);
  const speed = (page: Page) => page.getByLabel(locale.controls.speed);
  const button = (page: Page) => page.getByRole('button', { name: w.button });
  const map = (page: Page) => page.getByRole('application', { name: locale.map.label });

  async function open(page: Page): Promise<void> {
    await page.goto('/map');
    await expect(page.getByLabel(locale.controls.landscape)).toHaveValue('synthetic-01');
    await expect(dial(page)).toBeVisible();
  }

  test.describe(`wind ${language}`, () => {
    test.use({ locale: language, viewport: { width: 1280, height: 800 } });

    test('compass and numeric field stay in sync and work from the keyboard', async ({ page }) => {
      await mockApi(page);
      await open(page);
      await direction(page).fill('90');
      await expect(dial(page)).toHaveAttribute('aria-valuenow', '90');
      await expect(preset(page, 'E', 90)).toBeChecked();
      await dial(page).focus();
      await page.keyboard.press('ArrowRight');
      await expect(direction(page)).toHaveValue('95');
      await page.keyboard.press('PageDown');
      await expect(direction(page)).toHaveValue('50');
      await page.keyboard.press('Home');
      await expect(direction(page)).toHaveValue('0');
      // A preset by keyboard: Tab to the group, arrow to south, which selects it.
      await preset(page, 'N', 0).focus();
      await page.keyboard.press('ArrowRight');
      await page.keyboard.press('ArrowRight');
      await page.keyboard.press('ArrowRight');
      await page.keyboard.press('ArrowRight');
      await expect(direction(page)).toHaveValue('180');
      await expect(dial(page)).toHaveAttribute('aria-valuetext', new RegExp(w.names.S));
      // The dial can be dragged: a click to the right of the hub is east.
      const box = (await dial(page).boundingBox())!;
      await page.mouse.click(box.x + box.width - 6, box.y + box.height / 2);
      await expect(direction(page)).toHaveValue('90');
    });

    test('the arrow points east for an east wind and never covers or blocks the map', async ({
      page,
    }) => {
      const api = await mockApi(page);
      await open(page);
      await direction(page).fill('90');
      await map(page).click();
      const marker = page.locator('.ignition-marker');
      const tip = page.locator('.wind-arrow-tip');
      await expect(tip).toBeAttached();
      const m = (await marker.boundingBox())!;
      const t = (await tip.boundingBox())!;
      const centre = { x: m.x + m.width / 2, y: m.y + m.height / 2 };
      expect(t.x).toBeGreaterThan(centre.x + 30);
      expect(Math.abs(t.y - centre.y)).toBeLessThan(2);
      // Live: south turns it down, north turns it up.
      await direction(page).fill('180');
      let moved = (await tip.boundingBox())!;
      expect(moved.y).toBeGreaterThan(centre.y + 30);
      expect(Math.abs(moved.x - centre.x)).toBeLessThan(2);
      await direction(page).fill('0');
      moved = (await tip.boundingBox())!;
      expect(moved.y).toBeLessThan(centre.y - 30);
      // Decorative and click-through: hidden from assistive technology, no pointer events.
      await expect(page.locator('.wind-arrow')).toHaveCSS('pointer-events', 'none');
      await expect(page.locator('.wind-arrow svg')).toHaveAttribute('aria-hidden', 'true');
      await expect(page.locator('.wind-arrow')).not.toHaveAttribute('role', /.+/);
      // The ignition marker is above nothing: the arrow starts outside it.
      const arrowBox = (await page.locator('.wind-arrow-line').boundingBox())!;
      const gap = Math.hypot(
        Math.max(0, Math.abs(arrowBox.x + arrowBox.width / 2 - centre.x) - arrowBox.width / 2),
        Math.max(0, Math.abs(arrowBox.y + arrowBox.height / 2 - centre.y) - arrowBox.height / 2),
      );
      expect(gap).toBeGreaterThan(8);
      // A click on the arrow's own tip still reaches the map and moves the ignition point.
      await direction(page).fill('90');
      const before = await page.locator('.coordinates').textContent();
      const arrowTip = (await tip.boundingBox())!;
      await page.mouse.click(arrowTip.x, arrowTip.y);
      await expect(page.locator('.coordinates')).not.toHaveText(before!);
      // The request carries the wind of the field, as before.
      await page.getByRole('button', { name: locale.controls.run }).click();
      await expect(page.locator('.probability-image')).toBeVisible();
      expect(api.submitted[0].wind.toward_deg).toBe(90);
    });

    test('a mocked Open-Meteo answer fills both controls, from becomes toward', async ({
      page,
    }) => {
      await mockApi(page);
      const urls = await weather(page, 5.5, 270);
      await open(page);
      await expect(button(page)).toBeDisabled();
      await map(page).click();
      await button(page).click();
      await expect(speed(page)).toHaveValue('5.5');
      await expect(direction(page)).toHaveValue('90');
      await expect(dial(page)).toHaveAttribute('aria-valuenow', '90');
      await expect(page.locator('.current-wind [role="status"]')).not.toBeEmpty();
      expect(urls).toHaveLength(1);
      expect(new URL(urls[0]).searchParams.get('wind_speed_unit')).toBe('ms');
      await expect(page.getByRole('link', { name: 'Open-Meteo.com' })).toHaveAttribute(
        'href',
        'https://open-meteo.com/',
      );
      await expect(page.getByRole('link', { name: 'CC BY 4.0' })).toHaveAttribute(
        'href',
        'https://creativecommons.org/licenses/by/4.0/',
      );
      await speed(page).fill('7');
      await expect(speed(page)).toHaveValue('7');
    });

    test('a late answer after Run starts changes neither the fields nor the arrow', async ({
      page,
    }) => {
      const api = await mockApi(page);
      let release: () => void = () => {};
      const gate = new Promise<void>((resolve) => (release = resolve));
      await page.route(OPEN_METEO, async (route) => {
        await gate;
        // The app has cancelled the request by now; answering it may fail, which is fine.
        await route
          .fulfill({
            status: 200,
            contentType: 'application/json',
            headers: { 'access-control-allow-origin': '*' },
            body: JSON.stringify({ current: { wind_speed_10m: 7.4, wind_direction_10m: 270 } }),
          })
          .catch(() => {});
      });
      await open(page);
      await map(page).click();
      await button(page).click();
      await page.getByRole('button', { name: locale.controls.run }).click();
      release();
      await expect(page.locator('.probability-image')).toBeVisible();
      expect(api.submitted[0].wind).toEqual({ speed_ms: 6, toward_deg: 225 });
      await page.waitForTimeout(300);
      await expect(speed(page)).toHaveValue('6');
      await expect(direction(page)).toHaveValue('225');
      // 225 degrees is south-west: the arrow tip is left of and below the ignition marker.
      const m = (await page.locator('.ignition-marker').boundingBox())!;
      const t = (await page.locator('.wind-arrow-tip').boundingBox())!;
      expect(t.x).toBeLessThan(m.x);
      expect(t.y).toBeGreaterThan(m.y);
      await expect(page.locator('.current-wind [role="status"]')).toBeEmpty();
    });

    test('a failed request says so and leaves both controls unchanged', async ({ page }) => {
      await mockApi(page);
      await page.route(OPEN_METEO, (route) => route.abort('internetdisconnected'));
      await open(page);
      await map(page).click();
      await button(page).click();
      await expect(page.locator('.current-wind-message.is-failed')).toHaveText(w.unreachable);
      await expect(speed(page)).toHaveValue('6');
      await expect(direction(page)).toHaveValue('225');
      await expect(page.getByRole('button', { name: locale.controls.run })).toBeEnabled();
    });
  });

  for (const scheme of ['light', 'dark'] as const) {
    test.describe(`wind layout ${language} ${scheme} at 360 px`, () => {
      test.use({ locale: language, colorScheme: scheme, viewport: { width: 360, height: 780 } });

      test('has no horizontal scroll, 44 px targets and no axe violations', async ({ page }) => {
        await mockApi(page);
        await weather(page, 3, 90);
        await open(page);
        await map(page).click();
        await button(page).click();
        await expect(direction(page)).toHaveValue('270');
        for (const target of await page
          .locator('.wind-extras button, .wind-extras input, .wind-extras a, .compass')
          .all()) {
          const box = (await target.boundingBox())!;
          expect(box.width).toBeGreaterThanOrEqual(44);
          expect(box.height).toBeGreaterThanOrEqual(44);
        }
        expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBe(
          0,
        );
        await noViolations(page);
        // The error state is checked too.
        await page.unroute(OPEN_METEO);
        await page.route(OPEN_METEO, (route) => route.abort());
        await button(page).click();
        await expect(page.locator('.current-wind-message.is-failed')).toBeVisible();
        await noViolations(page);
        await page.screenshot({
          path: test.info().outputPath(`wind-${language}-${scheme}-360.png`),
          fullPage: true,
        });
      });
    });
  }
}
