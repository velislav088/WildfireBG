// SPDX-License-Identifier: GPL-3.0-or-later
// Cluster page (T-065, WIL-112): the machines, their states and the totals, live updates without
// a reload, the error and empty states, a phone in both languages and themes, and navigation. The
// page is lazy, so the home and map pages must not request its chunk (a production build; the
// e2e server builds and previews, see playwright.config.ts).
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import en from '../src/i18n/locales/en/common.json' with { type: 'json' };
import enHome from '../src/i18n/locales/en/home.json' with { type: 'json' };
import enCluster from '../src/i18n/locales/en/cluster.json' with { type: 'json' };
import bgCluster from '../src/i18n/locales/bg/cluster.json' with { type: 'json' };
import { jurorCluster, mockApi, mockCluster } from './mockApi';

interface WorkerFixture {
  name: string;
  device: string | null;
  state: 'online' | 'busy' | 'offline';
  last_seen_at: string;
  heartbeat_age_s: number;
  offline_since: string | null;
  completed_runs: number;
  median_run_ms: number | null;
}

const gpu: WorkerFixture = {
  name: 'Homelab GPU',
  device: 'cuda:NVIDIA GeForce RTX 5050',
  state: 'online',
  last_seen_at: '2026-12-02T10:00:00Z',
  heartbeat_age_s: 2,
  offline_since: null,
  completed_runs: 120,
  median_run_ms: 2600,
};
const cpu: WorkerFixture = {
  name: 'Backup CPU',
  device: 'cpu',
  state: 'busy',
  last_seen_at: '2026-12-02T10:00:00Z',
  heartbeat_age_s: 1,
  offline_since: null,
  completed_runs: 14,
  median_run_ms: 41000,
};
const laptop: WorkerFixture = {
  name: 'Laptop GPU',
  device: 'cuda:NVIDIA GeForce RTX 5050 Laptop GPU',
  state: 'offline',
  last_seen_at: '2026-12-02T09:40:00Z',
  heartbeat_age_s: 1200,
  offline_since: '2026-12-02T09:45:00Z',
  completed_runs: 30,
  median_run_ms: 3100,
};

interface Served {
  workers: WorkerFixture[] | 'down';
  stats: { computed_runs: number; members_simulated: number; queue_length: number } | 'down';
  hits: { workers: number; stats: number };
}

function stats(runs: number): Served['stats'] {
  return { computed_runs: runs, members_simulated: runs * 50, queue_length: 2 };
}

/** Serves the two cluster endpoints from `served`, which the test may change at any time. */
async function serve(page: Page, served: Partial<Served>): Promise<Served> {
  const state: Served = {
    workers: [gpu, cpu],
    stats: stats(164),
    hits: { workers: 0, stats: 0 },
    ...served,
  };
  await page.route(
    (url) => url.pathname === '/v1/workers' || url.pathname === '/v1/stats',
    (route) => {
      const isWorkers = new URL(route.request().url()).pathname === '/v1/workers';
      state.hits[isWorkers ? 'workers' : 'stats'] += 1;
      const body = isWorkers ? state.workers : state.stats;
      if (body === 'down') return route.fulfill({ status: 503, body: 'down' });
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(isWorkers ? { items: body } : body),
      });
    },
  );
  return state;
}

test.describe('cluster page', () => {
  test.use({ locale: 'en', viewport: { width: 1280, height: 800 } });

  test('lists both workers with their states and shows the totals', async ({ page }) => {
    await serve(page, {});
    await page.goto('/cluster');
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(enCluster.cluster.title);
    const workers = page.getByTestId('worker');
    await expect(workers).toHaveCount(2);
    await expect(workers.filter({ hasText: gpu.name })).toHaveAttribute('data-state', 'online');
    await expect(workers.filter({ hasText: cpu.name })).toHaveAttribute('data-state', 'busy');
    await expect(workers.filter({ hasText: gpu.name })).toContainText(
      enCluster.cluster.machines.state.online,
    );
    await expect(page.getByTestId('total-runs')).toHaveText('164');
    await expect(page.getByTestId('total-members')).toHaveText('8,200');
    await expect(page.getByTestId('queue-length')).toHaveText('2');
    await expect(page.getByTestId('compare')).toBeVisible();
    // 41 s against 2.6 s is not ranked: the runs behind the two medians may differ in size.
    await expect(page.getByTestId('compare-verdict')).not.toContainText('16');
  });

  // T-094: the juror's data of 3 December 2026. The processor's 20 ms median came from one tiny
  // run; it must not read as the fastest machine, and the totals must reconcile with the cards.
  test('the juror case shows no ranking and reconciles the totals', async ({ page }) => {
    await mockCluster(page, jurorCluster);
    await page.goto('/cluster');
    await expect(page.getByTestId('worker')).toHaveCount(3);
    await expect(page.locator('.cluster-bar-fill')).toHaveCount(0);
    const rows = page.getByTestId('compare-row');
    await expect(rows).toHaveCount(3);
    for (const row of await rows.all()) {
      await expect(row).toContainText(enCluster.cluster.compare.notComparable);
    }
    await expect(page.getByTestId('compare')).not.toContainText('20 ms');
    await expect(page.getByTestId('total-runs')).toHaveText('44');
    await expect(page.getByTestId('runs-split')).toContainText('By the machines below: 38.');
    await expect(page.getByTestId('runs-split')).toContainText('Not on their cards: 6 (');
    await expect(page.getByTestId('worker').first()).toContainText(
      enCluster.cluster.machines.unverified,
    );
    const results = await new AxeBuilder({ page }).analyze();
    expect(results.violations).toEqual([]);
  });

  test('a machine that stops is shown offline within seconds, without a reload', async ({
    page,
  }) => {
    await page.clock.install();
    const served = await serve(page, {});
    await page.goto('/cluster');
    const card = page.getByTestId('worker').filter({ hasText: cpu.name });
    await expect(card).toHaveAttribute('data-state', 'busy');
    await page.evaluate(() => ((window as unknown as { marker: number }).marker = 1));
    const before = served.hits.workers;
    served.workers = [
      gpu,
      { ...cpu, state: 'offline', offline_since: '2026-12-02T10:01:00Z', heartbeat_age_s: 70 },
    ];
    await page.clock.runFor(6000);
    await expect(card).toHaveAttribute('data-state', 'offline');
    expect(served.hits.workers).toBeGreaterThan(before);
    await expect(page.getByRole('status').filter({ hasText: cpu.name })).toHaveText(
      `${cpu.name}: ${enCluster.cluster.machines.state.offline}.`,
    );
    await expect(card.locator('time')).toHaveAttribute('datetime', '2026-12-02T10:01:00Z');
    // The page was not reloaded.
    expect(await page.evaluate(() => (window as unknown as { marker?: number }).marker)).toBe(1);
  });

  test('a finished run raises the totals', async ({ page }) => {
    await page.clock.install();
    const served = await serve(page, {});
    await page.goto('/cluster');
    await expect(page.getByTestId('total-runs')).toHaveText('164');
    served.stats = stats(165);
    await page.clock.runFor(6000);
    await expect(page.getByTestId('total-runs')).toHaveText('165');
    await expect(page.getByTestId('total-members')).toHaveText('8,250');
  });

  test('shows an alert when the API is down and recovers when it is back', async ({ page }) => {
    const served = await serve(page, { workers: 'down', stats: 'down' });
    await page.goto('/cluster');
    const alert = page.getByRole('alert');
    await expect(alert).toContainText(enCluster.cluster.status.errorTitle);
    await expect(page.getByTestId('worker')).toHaveCount(0);
    served.workers = [gpu, cpu];
    served.stats = stats(164);
    await alert.getByRole('button', { name: enCluster.cluster.status.retry }).click();
    await expect(page.getByTestId('worker')).toHaveCount(2);
    await expect(page.getByRole('alert')).toHaveCount(0);
    await expect(page.getByTestId('total-runs')).toHaveText('164');
  });

  test('shows the empty message when no machine has reported in', async ({ page }) => {
    await serve(page, { workers: [] });
    await page.goto('/cluster');
    await expect(page.getByTestId('cluster-empty')).toHaveText(enCluster.cluster.machines.empty);
    await expect(page.getByTestId('worker')).toHaveCount(0);
    await expect(page.getByTestId('total-runs')).toBeVisible();
  });
});

for (const [language, cluster] of [
  ['en', enCluster],
  ['bg', bgCluster],
] as const) {
  for (const scheme of ['light', 'dark'] as const) {
    test.describe(`cluster phone ${language} ${scheme}`, () => {
      test.use({ locale: language, colorScheme: scheme, viewport: { width: 360, height: 740 } });

      test('fits the screen, has large targets and passes axe with all three states', async ({
        page,
      }) => {
        await serve(page, { workers: [gpu, cpu, laptop] });
        await page.goto('/cluster');
        await expect(page.getByRole('heading', { level: 1 })).toHaveText(cluster.cluster.title);
        const workers = page.getByTestId('worker');
        await expect(workers).toHaveCount(3);
        await expect(workers.nth(0)).toHaveAttribute('data-state', 'online');
        await expect(workers.nth(1)).toHaveAttribute('data-state', 'busy');
        await expect(workers.nth(2)).toHaveAttribute('data-state', 'offline');
        await expect(page.locator('html')).toHaveAttribute('lang', language);
        expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(
          true,
        );
        const small: string[] = [];
        for (const target of await page.locator('button, a').all()) {
          const box = await target.boundingBox();
          if (box!.height < 44) {
            small.push(`${await target.evaluate((e) => e.outerHTML.slice(0, 80))} ${box!.height}`);
          }
        }
        expect(small).toEqual([]);
        const results = await new AxeBuilder({ page }).analyze();
        await test.info().attach('axe-results', {
          body: JSON.stringify(results, null, 2),
          contentType: 'application/json',
        });
        expect(results.violations).toEqual([]);
      });
    });
  }
}

test.describe('cluster navigation', () => {
  test.use({ locale: 'en', viewport: { width: 1280, height: 800 } });

  test('the home link opens the page and the brand link returns, without a reload', async ({
    page,
  }) => {
    await mockApi(page);
    await serve(page, {});
    await page.goto('/');
    await page.evaluate(() => ((window as unknown as { marker: number }).marker = 1));
    await page.getByRole('link', { name: enHome.home.links.cluster }).click();
    await expect(page).toHaveURL(/\/cluster$/);
    await expect(page.getByTestId('worker')).toHaveCount(2);
    // The brand, not the "Home page" link in the row of page links under the header.
    await page
      .getByRole('link', { name: `${en.app.title}: ${enCluster.cluster.homeLink}` })
      .click();
    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(enHome.home.title);
    expect(await page.evaluate(() => (window as unknown as { marker?: number }).marker)).toBe(1);
  });

  test('the command menu opens the page from the map', async ({ page }) => {
    await mockApi(page);
    await serve(page, {});
    await page.goto('/map');
    await expect(page.getByLabel(en.controls.landscape)).toHaveValue('synthetic-01');
    await page.keyboard.press('ControlOrMeta+k');
    const menu = page.getByRole('dialog', { name: en.commands.title });
    await expect(menu).toBeVisible();
    await page.getByRole('combobox', { name: en.commands.search }).fill(en.commands.cluster);
    await expect(menu.getByRole('option', { name: en.commands.cluster })).toBeVisible();
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL(/\/cluster$/);
    await expect(page.getByTestId('worker')).toHaveCount(2);
  });

  // The e2e server serves a production build (npm run build, vite preview), where the lazy page
  // is its own file named Cluster-<hash>.js. The positive check proves the naming holds.
  test('the home and map pages do not request the cluster chunk', async ({ page }) => {
    await mockApi(page);
    await serve(page, {});
    const requested: string[] = [];
    page.on('request', (request) => requested.push(request.url()));
    await page.goto('/');
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    await page.waitForLoadState('networkidle');
    await page.goto('/map');
    await expect(page.getByLabel(en.controls.landscape)).toHaveValue('synthetic-01');
    await page.waitForLoadState('networkidle');
    expect(requested.filter((url) => url.includes('/Cluster-'))).toEqual([]);
    await page.goto('/cluster');
    await expect(page.getByTestId('worker')).toHaveCount(2);
    expect(requested.some((url) => /\/assets\/Cluster-[^/]*\.js/.test(url))).toBe(true);
  });
});
