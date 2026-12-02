// SPDX-License-Identifier: GPL-3.0-or-later
// T-037: the result line (when, where, how long) and the list of recent runs of this session.
// The shared mock answers every run with the current time and a CPU. These tests give the runs
// fixed times and devices by rewriting the JSON of GET /v1/runs/{id} inside the page, so
// e2e/mockApi.ts stays as it is.
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import en from '../src/i18n/locales/en/common.json' with { type: 'json' };
import bg from '../src/i18n/locales/bg/common.json' with { type: 'json' };
import enHistory from '../src/i18n/locales/en/history.json' with { type: 'json' };
import bgHistory from '../src/i18n/locales/bg/history.json' with { type: 'json' };
import { mockApi } from './mockApi';
import { open } from './helpers';

/** Run N finished at 10:1N:00.400 UTC, after 400 ms: run 1 on a CPU, run 2 on a graphics card of
 *  the worker "Homelab", run 3 without a device. In Europe/Sofia (UTC+2) that is 12:1N. */
async function timedRuns(page: Page): Promise<void> {
  await page.addInitScript(() => {
    const original = window.fetch.bind(window);
    window.fetch = async (input, init) => {
      const response = await original(input, init);
      const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
      const match = /\/v1\/runs\/run_e2e_(\d+)$/.exec(new URL(url, location.href).pathname);
      if (!match || !response.ok) return response;
      const body = await response.json();
      if (body.state !== 'succeeded') return new Response(JSON.stringify(body), response);
      const order = Number(match[1]);
      body.started_at = `2026-12-02T10:1${order}:00.000Z`;
      body.finished_at = `2026-12-02T10:1${order}:00.400Z`;
      if (order === 1) body.device = 'cpu';
      if (order === 2) {
        body.device = 'cuda:NVIDIA GeForce GTX 1660';
        body.worker = 'Homelab';
      }
      if (order === 3) {
        delete body.device;
        body.worker = null;
      }
      if (order === 1) body.worker = null;
      return new Response(JSON.stringify(body), response);
    };
  });
}

const expected = {
  en: {
    time: (n: number) => `Dec 2, 2026, 12:1${n} PM`,
    cpu: 'processor (CPU)',
    gpu: 'NVIDIA GeForce GTX 1660 (graphics card)',
    short: '0.4 sec',
  },
  bg: {
    time: (n: number) => `2.12.2026 г., 12:1${n}`,
    cpu: 'процесор (CPU)',
    gpu: 'NVIDIA GeForce GTX 1660 (видеокарта)',
    short: '0,4 сек',
  },
} as const;

const flat = (text: string | null): string => (text ?? '').replace(/\s/g, ' ');

for (const [language, locale, history] of [
  ['en', en, enHistory],
  ['bg', bg, bgHistory],
] as const) {
  test.describe(`run history ${language}`, () => {
    test.use({
      locale: language,
      timezoneId: 'Europe/Sofia',
      viewport: { width: 1280, height: 800 },
    });
    const text = expected[language];
    const line = (page: Page) => page.locator('.run-line');

    async function runNumber(page: Page, n: number): Promise<void> {
      await page.getByRole('application', { name: locale.map.label }).click();
      await page.getByRole('button', { name: locale.controls.run }).click();
      await expect(
        page.getByText(locale.status.runId.replace('{{id}}', `run_e2e_${n}`)),
      ).toBeVisible();
      await expect(page.getByText(locale.status.succeeded, { exact: true })).toBeVisible();
      await expect(page.locator('.probability-image')).toBeVisible();
      await expect(line(page).locator('time')).toHaveAttribute(
        'datetime',
        `2026-12-02T10:1${n}:00.400Z`,
      );
    }

    test('says when, where and how long, in the browser zone and the page language', async ({
      page,
    }) => {
      await mockApi(page);
      await timedRuns(page);
      await open(page, locale);
      await runNumber(page, 1);
      const sentence = flat(await line(page).textContent());
      expect(sentence).toContain(text.time(1));
      expect(sentence).toContain(text.cpu);
      expect(sentence).toContain(text.short);
      expect(sentence).not.toContain('Homelab');
      await expect(line(page).getByRole('link')).toHaveAttribute('href', '/cluster');

      await runNumber(page, 2);
      const gpu = flat(await line(page).textContent());
      expect(gpu).toContain(text.time(2));
      expect(gpu).toContain(`Homelab, ${text.gpu}`);
      expect(gpu).not.toContain(text.cpu);

      await runNumber(page, 3);
      const none = flat(await line(page).textContent());
      expect(none).toContain(text.time(3));
      expect(none).not.toContain(text.cpu);
      expect(none).not.toContain(text.gpu);
      expect(none).not.toContain('Homelab');
      await expect(page.getByRole('alert')).toHaveCount(0);
    });

    test('a run chosen from the list is drawn again, without a new run, with its own time', async ({
      page,
    }) => {
      const api = await mockApi(page);
      await timedRuns(page);
      await open(page, locale);
      await runNumber(page, 1);
      await runNumber(page, 2);
      const list = page.getByRole('region', { name: history.history.title });
      const items = list.getByRole('button');
      await expect(items).toHaveCount(2);
      await expect(items.nth(0)).toHaveAttribute('aria-current', 'true');
      expect(api.submitted).toHaveLength(2);

      await items.nth(1).click();
      await expect(line(page).locator('time')).toHaveAttribute(
        'datetime',
        '2026-12-02T10:11:00.400Z',
      );
      await expect(page.locator('.probability-image')).toBeVisible();
      expect(flat(await line(page).textContent())).toContain(text.time(1));
      expect(flat(await line(page).textContent())).toContain(text.cpu);
      await expect(items.nth(1)).toHaveAttribute('aria-current', 'true');
      // Opened, not computed: still two submissions, and Undo brings the replaced result back.
      expect(api.submitted).toHaveLength(2);
      await page
        .getByRole('status')
        .filter({ hasText: locale.undo.replaced })
        .getByRole('button', { name: locale.undo.action })
        .click();
      await expect(line(page).locator('time')).toHaveAttribute(
        'datetime',
        '2026-12-02T10:12:00.400Z',
      );
      expect(api.submitted).toHaveLength(2);
    });

    test('keeps the last five runs after a reload of the page', async ({ page }) => {
      await mockApi(page);
      await timedRuns(page);
      await open(page, locale);
      await runNumber(page, 1);
      await page.reload();
      await expect(page.getByLabel(locale.controls.landscape)).toHaveValue('synthetic-01');
      await expect(
        page.getByRole('region', { name: history.history.title }).getByRole('button'),
      ).toHaveCount(1);
    });
  });

  for (const scheme of ['light', 'dark'] as const) {
    test.describe(`run history ${language} ${scheme} on a phone`, () => {
      test.use({
        locale: language,
        timezoneId: 'Europe/Sofia',
        colorScheme: scheme,
        viewport: { width: 360, height: 780 },
      });

      test('fits 360 px, has 44 px targets and passes axe', async ({ page }, info) => {
        await mockApi(page);
        await timedRuns(page);
        await open(page, locale);
        for (const n of [1, 2]) {
          await page.getByRole('application', { name: locale.map.label }).click();
          await page.getByRole('button', { name: locale.controls.run }).click();
          await expect(
            page.getByText(locale.status.runId.replace('{{id}}', `run_e2e_${n}`)),
          ).toBeVisible();
          await expect(page.locator('.run-line time')).toHaveAttribute(
            'datetime',
            `2026-12-02T10:1${n}:00.400Z`,
          );
        }
        await page.locator('.run-history').scrollIntoViewIfNeeded();
        expect(
          await page.evaluate(
            () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
          ),
        ).toBeLessThanOrEqual(0);
        const heights = await page
          .locator('.run-item, .run-line a')
          .evaluateAll((nodes) => nodes.map((node) => node.getBoundingClientRect().height));
        expect(heights.length).toBe(3);
        for (const height of heights) expect(height).toBeGreaterThanOrEqual(44);
        const results = await new AxeBuilder({ page }).analyze();
        expect(results.violations).toEqual([]);
        await page.screenshot({
          path: info.outputPath(`history-360-${language}-${scheme}.png`),
          fullPage: false,
        });
      });
    });
  }
}
