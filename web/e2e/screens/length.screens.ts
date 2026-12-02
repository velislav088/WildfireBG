// SPDX-License-Identifier: GPL-3.0-or-later
// Reproduce T-048 review screenshots with playwright.screens.config.ts (not part of CI).
import { mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { expect, test } from '@playwright/test';
import en from '../../src/i18n/locales/en/common.json' with { type: 'json' };
import bg from '../../src/i18n/locales/bg/common.json' with { type: 'json' };
import { mockApi } from '../mockApi';

const out = fileURLToPath(new URL('../../../docs/demo/screenshots/T-048/', import.meta.url));
mkdirSync(out, { recursive: true });

for (const [language, locale] of [
  ['en', en],
  ['bg', bg],
] as const) {
  for (const size of [
    { name: 'desktop', width: 1280, height: 800 },
    { name: 'mobile', width: 360, height: 780 },
  ]) {
    for (const scheme of ['light', 'dark'] as const) {
      test.describe(`${language} ${size.name} ${scheme}`, () => {
        test.use({
          locale: language,
          colorScheme: scheme,
          viewport: { width: size.width, height: size.height },
        });
        test('simulation length control', async ({ page }) => {
          await mockApi(page);
          await page.goto('/map');
          await expect(page.getByLabel(locale.controls.landscape)).toHaveValue('synthetic-01');
          const group = page.getByRole('group', { name: locale.controls.length });
          await expect(group.getByRole('radio')).toHaveCount(3);
          await expect(
            group.getByRole('radio', { name: new RegExp(locale.controls.lengthStandard) }),
          ).toBeChecked();
          await group.getByRole('radio', { name: new RegExp(locale.controls.lengthLong) }).check();
          await expect(page.getByText(locale.controls.lengthLongNote)).toBeVisible();
          await group.scrollIntoViewIfNeeded();
          expect(
            await group
              .locator('.length-name')
              .evaluateAll((names) => names.map((name) => name.scrollWidth > name.clientWidth)),
          ).toEqual([false, false, false]);
          expect(
            await page.evaluate(
              () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
            ),
          ).toBeLessThanOrEqual(0);
          await page.screenshot({
            path: `${out}${language}-${size.name}-${scheme}.png`,
            fullPage: size.name === 'mobile',
            animations: 'disabled',
          });
        });
      });
    }
  }
}
