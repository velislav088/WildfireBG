// SPDX-License-Identifier: GPL-3.0-or-later
// The site's Content-Security-Policy (T-077). Caddy sends it in production; here every page the
// browser loads gets the exact policy from deploy/Caddyfile, and the main flows must run without
// a single violation. An inline style or script added later fails this test instead of breaking
// the public site. See docs/security.md.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { expect, test, type Page } from '@playwright/test';
import en from '../src/i18n/locales/en/common.json' with { type: 'json' };
import { mockApi } from './mockApi';

const caddyfile = readFileSync(
  fileURLToPath(new URL('../../deploy/Caddyfile', import.meta.url)),
  'utf8',
);
const policy = /header @web Content-Security-Policy "([^"]+)"/.exec(caddyfile)?.[1] ?? '';

/** Adds the production policy to every page and records each violation the browser reports. */
async function enforce(page: Page): Promise<string[]> {
  const violations: string[] = [];
  await page.route(
    (url) => !url.pathname.startsWith('/v1/'),
    async (route) => {
      if (route.request().resourceType() !== 'document') return route.fallback();
      const response = await route.fetch();
      return route.fulfill({
        response,
        headers: { ...response.headers(), 'content-security-policy': policy },
      });
    },
  );
  await page.exposeFunction('reportViolation', (text: string) => violations.push(text));
  await page.addInitScript(() => {
    document.addEventListener('securitypolicyviolation', (event) => {
      const report = (window as unknown as { reportViolation: (text: string) => void })
        .reportViolation;
      report(
        `${event.effectiveDirective} ${event.blockedURI} ${event.sourceFile}:${event.lineNumber}`,
      );
    });
  });
  page.on('console', (message) => {
    if (message.type() === 'error' && /Content Security Policy/i.test(message.text())) {
      violations.push(message.text());
    }
  });
  return violations;
}

test.use({ locale: 'en', viewport: { width: 1280, height: 800 } });

test('the policy is the strict one: no unsafe-inline, no eval, no framing', () => {
  expect(policy).toContain("default-src 'self'");
  expect(policy).toContain("frame-ancestors 'none'");
  expect(policy).toContain("object-src 'none'");
  expect(policy).not.toContain('unsafe-inline');
  expect(policy).not.toContain('unsafe-eval');
});

test('home, map with a run and the wind arrow, cluster and not-found run under the policy', async ({
  page,
}) => {
  const violations = await enforce(page);
  await mockApi(page);
  await page.route(/^https:\/\/api\.open-meteo\.com\/v1\/forecast/, (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      headers: { 'access-control-allow-origin': '*' },
      body: JSON.stringify({ current: { wind_speed_10m: 4, wind_direction_10m: 270 } }),
    }),
  );

  await page.goto('/');
  await expect(page.locator('main')).toBeVisible();
  // The theme script in index.html runs only if its hash is in the policy.
  await expect(page.locator('html')).toHaveClass(/route-home/);

  await page.goto('/map');
  await expect(page.getByLabel(en.controls.landscape)).toHaveValue('synthetic-01');
  await page.getByLabel(en.controls.direction).fill('90');
  await page.getByRole('application', { name: en.map.label }).click();
  // The wind arrow is HTML inside a Leaflet marker: it must turn without an inline style.
  const tip = page.locator('.wind-arrow-tip');
  const marker = page.locator('.ignition-marker');
  await expect(tip).toBeAttached();
  const t = (await tip.boundingBox())!;
  const m = (await marker.boundingBox())!;
  expect(t.x).toBeGreaterThan(m.x + m.width / 2 + 30);
  await page.getByRole('button', { name: en.controls.run }).click();
  await expect(page.locator('.probability-image')).toBeVisible();

  await page.goto('/cluster');
  await expect(page.locator('main')).toBeVisible();

  // The not-found page (T-095), and the favicon every page links: img-src 'self' allows it.
  await page.goto('/no-such-page');
  await expect(page.locator('main h1')).toBeVisible();
  const icon = await page.evaluate(async () => {
    const href = document.querySelector('link[rel="icon"]')?.getAttribute('href') ?? '';
    const image = new Image();
    image.src = href;
    await image.decode();
    return href;
  });
  expect(icon).toBe('/favicon.svg');

  expect(violations).toEqual([]);
});

test('the reading pages run under the policy, figures and all', async ({ page }) => {
  const violations = await enforce(page);
  const errors: string[] = [];
  page.on('console', (message) => {
    if (message.type() === 'error') errors.push(message.text());
  });
  for (const path of ['/guide', '/how-it-works', '/method']) {
    await page.goto(path);
    await expect(page.locator('#learn-main h1')).toBeVisible();
    // The drawings, the toy ensemble and the bars are coloured and sized through the DOM.
    await expect(page.locator('#learn-main :is(svg, .learn-figure)').first()).toBeVisible();
  }
  expect(violations).toEqual([]);
  expect(errors).toEqual([]);
});

test('the check works: an inline style is reported under the policy', async ({ page }) => {
  const violations = await enforce(page);
  await mockApi(page);
  await page.goto('/map');
  await expect(page.getByLabel(en.controls.landscape)).toHaveValue('synthetic-01');
  await page.evaluate(() => {
    const probe = document.createElement('div');
    probe.innerHTML = '<span style="color: red">probe</span>';
    document.body.append(probe);
  });
  await expect.poll(() => violations.length).toBeGreaterThan(0);
});
