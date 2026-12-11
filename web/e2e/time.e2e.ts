// SPDX-License-Identifier: GPL-3.0-or-later
// Watching the fire grow (T-053): the time control, the animated overlay and the growth chart.
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import enCommon from '../src/i18n/locales/en/common.json' with { type: 'json' };
import bgCommon from '../src/i18n/locales/bg/common.json' with { type: 'json' };
import enTime from '../src/i18n/locales/en/time.json' with { type: 'json' };
import bgTime from '../src/i18n/locales/bg/time.json' with { type: 'json' };
import { mockApi } from './mockApi';

// The time control's text loads with it (time.json), apart from the first screen's (common.json).
const en = { ...enCommon, ...enTime };
const bg = { ...bgCommon, ...bgTime };

async function runToResult(page: Page, locale: typeof en): Promise<void> {
  await page.goto('/map');
  await expect(page.getByLabel(locale.controls.landscape)).toHaveValue('synthetic-01');
  await page.getByRole('application', { name: locale.map.label }).click();
  await page.getByRole('button', { name: locale.controls.run }).click();
  await expect(page.locator('.probability-image')).toBeVisible();
}

/** The number of overlay pixels that are not transparent. */
const shown = (page: Page) =>
  page.locator('.probability-image').evaluate((element) => {
    const canvas = element as HTMLCanvasElement;
    const data = canvas.getContext('2d')!.getImageData(0, 0, canvas.width, canvas.height).data;
    let count = 0;
    for (let index = 3; index < data.length; index += 4) if (data[index] > 0) count++;
    return count;
  });

test.describe('time control', () => {
  test.use({ locale: 'en', viewport: { width: 1280, height: 800 } });

  test('shows the whole result first, then the slider takes the fire back in time', async ({
    page,
  }) => {
    await mockApi(page);
    await runToResult(page, en);
    const slider = page.getByRole('slider', { name: en.time.slider });
    await expect(slider).toBeVisible();
    const total = await shown(page);
    expect(total).toBeGreaterThan(100);
    const last = Number(await slider.getAttribute('max'));
    await expect(slider).toHaveValue(String(last));

    await slider.fill('1');
    await expect.poll(() => shown(page)).toBeLessThan(total / 10);
    await expect(page.locator('.time-moment')).toContainText('step 1 of');

    // Back at the last step the picture equals the static result.
    await slider.fill(String(last));
    await expect.poll(() => shown(page)).toBe(total);
  });

  test('plays, can be paused, and plays again from the end', async ({ page }) => {
    await mockApi(page);
    await runToResult(page, en);
    await page.getByRole('button', { name: en.time.play, exact: true }).click();
    const pause = page.getByRole('button', { name: en.time.pause });
    await expect(pause).toBeVisible();
    await expect.poll(() => shown(page)).toBeLessThan(200);
    await page.waitForTimeout(1500);
    await pause.click();
    const paused = await page.getByRole('slider', { name: en.time.slider }).inputValue();
    await page.waitForTimeout(500);
    await expect(page.getByRole('slider', { name: en.time.slider })).toHaveValue(paused);
    expect(Number(paused)).toBeGreaterThan(1);
    expect(Number(paused)).toBeLessThan(
      Number(await page.getByRole('slider', { name: en.time.slider }).getAttribute('max')),
    );
    await expect(page.getByRole('button', { name: en.time.play })).toBeVisible();
  });

  test('the area readout grows with the slider and returns to its full value at the end', async ({
    page,
  }) => {
    await mockApi(page);
    await runToResult(page, en);
    const slider = page.getByRole('slider', { name: en.time.slider });
    const readout = page.locator('.time-readouts dd').first();
    const last = Number(await slider.getAttribute('max'));
    const atEnd = await readout.innerText();
    await slider.fill('20'); // the fixture's fire arrives by step 47
    const early = await readout.innerText();
    expect(Number.parseFloat(early.replace(/[^\d.]/g, ''))).toBeLessThan(
      Number.parseFloat(atEnd.replace(/[^\d.]/g, '')),
    );
    await slider.fill(String(last));
    await expect(readout).toHaveText(atEnd);
    await expect(page.getByRole('img', { name: /Burned area over the run/ })).toBeVisible();
  });

  test('the slider and the play button work from the keyboard', async ({ page }) => {
    await mockApi(page);
    await runToResult(page, en);
    const slider = page.getByRole('slider', { name: en.time.slider });
    const before = Number(await slider.inputValue());
    await slider.focus();
    await page.keyboard.press('ArrowLeft');
    await expect(slider).toHaveValue(String(before - 1));
    // Start playing from early in the run, so it does not end within a frame.
    await slider.fill('5');
    await page.getByRole('button', { name: en.time.play, exact: true }).focus();
    await page.keyboard.press('Enter');
    await expect(page.getByRole('button', { name: en.time.pause })).toBeVisible();
    await page.keyboard.press('Space');
    await expect(page.getByRole('button', { name: en.time.play })).toBeVisible();
  });

  test('undoing a new run while it plays restores the earlier result at rest', async ({ page }) => {
    await mockApi(page);
    await runToResult(page, en);
    await page.getByRole('button', { name: en.controls.run }).click();
    const replaced = page.getByRole('status').filter({ hasText: en.undo.replaced });
    await expect(replaced).toBeVisible();
    const slider = page.getByRole('slider', { name: en.time.slider });
    await slider.fill('5');
    await page.getByRole('button', { name: en.time.play, exact: true }).click();
    await expect(page.getByRole('button', { name: en.time.pause })).toBeVisible();

    await replaced.getByRole('button', { name: en.undo.action }).click();
    await expect(page.getByRole('button', { name: en.time.play, exact: true })).toBeVisible();
    const last = (await slider.getAttribute('max'))!;
    await expect(slider).toHaveValue(last);
    // The replaced result's playback does not carry over and move the restored slider.
    await page.waitForTimeout(800);
    await expect(slider).toHaveValue(last);
  });

  test('without an arrival-time raster the app behaves as before', async ({ page }) => {
    await mockApi(page, { noArrival: true });
    await runToResult(page, en);
    await expect(page.getByRole('slider', { name: en.time.slider })).toHaveCount(0);
    await expect(page.getByRole('slider', { name: en.overlay.opacity })).toBeVisible();
  });
});

// A run's own time scale (ADR-0029, items 11 and 12).
test.describe('time scale of a run', () => {
  test.use({ locale: 'en', viewport: { width: 1280, height: 800 } });
  const moment = (page: Page) => page.locator('.time-moment');

  test('a calibrated run: hours and minutes from its 6 s step, with the report link', async ({
    page,
  }) => {
    await mockApi(page);
    await runToResult(page, en);
    const slider = page.getByRole('slider', { name: en.time.slider });
    await expect(slider).toHaveAttribute('max', '600');
    await slider.fill('250');
    await expect(moment(page)).toHaveText('step 250 of 600, ≈ 25 min');
    await expect(page.locator('.summary')).toContainText('≈ 1 h');
    await expect(page.getByRole('link', { name: en.time.basis.link })).toHaveAttribute(
      'href',
      /\/docs\/model\/calibration\.md$/,
    );
    await expect(page.locator('.time-caution')).toHaveCount(0);
  });

  test('an old run: the approximate 12 s grass scale, said in words', async ({ page }) => {
    await mockApi(page, { time: 'old', echoSteps: 400 });
    await runToResult(page, en);
    const slider = page.getByRole('slider', { name: en.time.slider });
    await expect(slider).toHaveAttribute('max', '400');
    await slider.fill('120');
    await expect(moment(page)).toHaveText('step 120 of 400, ≈ 24 min');
    await expect(page.locator('.time-basis')).toContainText('12 s per step');
    await expect(page.getByRole('link', { name: en.time.basis.link })).toBeVisible();
  });

  test('a run without time fields: steps only, nothing guesses a time', async ({ page }) => {
    await mockApi(page, { time: 'none', echoSteps: 400 });
    await runToResult(page, en);
    const slider = page.getByRole('slider', { name: en.time.slider });
    await slider.fill('120');
    await expect(moment(page)).toHaveText('step 120 of 400');
    await expect(page.locator('.result')).not.toContainText('≈');
    await expect(page.getByText(en.time.basis.none)).toBeVisible();
  });

  test('a run outside the calibrated domain shows a visible caution', async ({ page }) => {
    await mockApi(page, { time: 'outside' });
    await runToResult(page, en);
    const note = page.getByRole('note', { name: en.time.outsideTitle });
    await expect(note).toBeVisible();
    await expect(note).toContainText('2 to 12 m/s');
  });
});

test.describe('reduced motion', () => {
  test.use({ locale: 'en', viewport: { width: 1280, height: 800 }, reducedMotion: 'reduce' });

  test('nothing plays by itself, and the slider still works', async ({ page }) => {
    await mockApi(page);
    await runToResult(page, en);
    const slider = page.getByRole('slider', { name: en.time.slider });
    const value = await slider.inputValue();
    await page.waitForTimeout(1200);
    await expect(slider).toHaveValue(value);
    await expect(page.getByRole('button', { name: en.time.play, exact: true })).toBeVisible();
    await slider.fill('3');
    await expect(slider).toHaveValue('3');
  });
});

for (const [language, locale] of [
  ['en', en],
  ['bg', bg],
] as const) {
  for (const viewport of [
    { width: 1280, height: 800 },
    { width: 360, height: 780 },
  ]) {
    for (const colorScheme of ['light', 'dark'] as const) {
      test.describe(`time control ${language} ${viewport.width}px ${colorScheme}`, () => {
        test.use({ locale: language, viewport, colorScheme });

        test('passes axe and does not overflow', async ({ page }) => {
          // Outside the calibrated domain, so the caution is checked as well.
          await mockApi(page, { time: 'outside' });
          await runToResult(page, locale);
          await expect(page.getByRole('slider', { name: locale.time.slider })).toBeVisible();
          await page.getByRole('slider', { name: locale.time.slider }).fill('5');
          await expect(page.locator('.time-caution')).toBeVisible();
          const results = await new AxeBuilder({ page }).analyze();
          expect(results.violations).toEqual([]);
          const overflow = await page.evaluate(
            () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
          );
          expect(overflow).toBe(0);
        });
      });
    }
  }
}
