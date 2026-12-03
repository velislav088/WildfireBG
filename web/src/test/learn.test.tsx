// SPDX-License-Identifier: GPL-3.0-or-later
// The reading pages (T-067): routes, the frame, each page in both languages, and every number
// checked against the repository file it is copied from.
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { afterEach, describe, expect, it } from 'vitest';
import { act, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Learn from '../learn/Learn';
import Guide from '../learn/Guide';
import HowItWorks from '../learn/HowItWorks';
import Method from '../learn/Method';
import { EQUIVALENCE, KRESNA, MODEL, SOURCES, SPEED, TESTS, sourceUrl } from '../learn/facts';
import { routeOf } from '../router';
import i18n from '../i18n';

afterEach(async () => {
  window.history.pushState(null, '', '/');
  await act(async () => {
    await i18n.changeLanguage('en');
  });
});

const root = resolve(__dirname, '../../..');
const read = (path: string): string => readFileSync(resolve(root, path), 'utf8');
const en = (value: number, digits = 0): string =>
  new Intl.NumberFormat('en', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value);

describe('routes', () => {
  it('maps the three paths to their pages, with or without a trailing slash', () => {
    expect(routeOf('/guide')).toBe('guide');
    expect(routeOf('/how-it-works/')).toBe('how');
    expect(routeOf('/method')).toBe('method');
    expect(routeOf('/map')).toBe('map');
    expect(routeOf('/cluster')).toBe('cluster');
    expect(routeOf('/')).toBe('home');
    expect(routeOf('/Guide')).toBe('home');
    expect(routeOf('/constructor')).toBe('home');
  });
});

describe('numbers', () => {
  it('uses only numbers that are in the cited files, with the same value', () => {
    const report = read(SOURCES.report);
    const benchmarks = read(SOURCES.benchmarks);
    const validation = read(SOURCES.validation);
    const cases: [string, string, string][] = [
      ['cell size', report, `(${en(MODEL.cellMetres)} m on the real tile)`],
      ['grid', report, `${en(MODEL.gridCells)} × ${en(MODEL.gridCells)} cells of 30 m`],
      ['neighbours', report, `among its ${en(MODEL.neighbours)} neighbours`],
      ['fuel classes', report, 'five fuel classes'],
      ['cap', report, `\`max_ignition_probability\` ${en(MODEL.maxProbability, 2)}`],
      ['grass calm', report, `p = ${en(MODEL.grassCalm, 3)} per step`],
      [
        'grass wind',
        report,
        `about ${en(MODEL.grassWind, 2)} with a ${en(MODEL.grassWindSpeed)} m/s`,
      ],
      ['members', report, `(${en(MODEL.members)} in the web app`],
      ['step', report, `${en(MODEL.stepSeconds)} s per step`],
      ['wind range', read('web/src/i18n/locales/en/common.json'), `0 to ${MODEL.windMax} m/s`],
      ['undo', read('web/DESIGN.md'), `for ${MODEL.undoSeconds} s`],
      ['runs', report, `All ${EQUIVALENCE.runs} runs gave identical maps`],
      ['seeds', report, 'each with seeds 11, 22 and 33 and 500 members'],
      ['tolerance', report, `≤ ${en(EQUIVALENCE.tolerance, 2)}`],
      ['difference', report, `maximum difference ${EQUIVALENCE.maxDifference}`],
      [
        'broken',
        benchmarks,
        `differences of ${en(EQUIVALENCE.brokenLow, 2)} to ${en(EQUIVALENCE.brokenHigh, 2)}`,
      ],
      ['broken change', report, `deliberate ${EQUIVALENCE.brokenChangePercent} %`],
      ['benchmark set-up', report, `${SPEED.steps} steps, median of ${SPEED.runsForMedian} runs`],
      ['speed-up range', read('web/src/home/content.ts'), `speedupLow: ${SPEED.speedupLow}`],
      ['speed-up range', read('web/src/home/content.ts'), `speedupHigh: ${SPEED.speedupHigh}`],
      ['figure cpu', report, `| ${SPEED.cpuSeconds.toFixed(2)} s | ${SPEED.gpuSeconds} s |`],
      ['app engine', report, `${SPEED.appEngineGpu} s\non the GPU against ${SPEED.appEngineCpu} s`],
      ['app browser', report, `waited ${SPEED.appBrowserGpu} s against ${SPEED.appBrowserCpu} s`],
      ['observed', report, `**${en(KRESNA.observedHa, 1)} ha**`],
      ['reference', report, `${en(KRESNA.referenceHa)} ha |`],
      ['threshold', report, `by about ${KRESNA.thresholdShiftHa} ha`],
      ['planned', report, 'eleven runs whose settings were written down before'],
      [
        'primary run',
        report,
        `${KRESNA.primaryWind} m/s wind toward ${KRESNA.primaryToward}° and ${KRESNA.primarySteps} steps`,
      ],
      ['primary', report, `**${en(KRESNA.primaryJaccard, 2)}** at the 0.5 threshold`],
      ['best', report, `**${en(KRESNA.bestJaccard, 2)}** (wind toward ${KRESNA.bestToward}°)`],
      [
        'predicted',
        report,
        `about ${en(KRESNA.predictedLowHa)} to ${en(KRESNA.predictedHighHa)} ha against ${en(KRESNA.observedShortHa)} ha`,
      ],
      ['offset', report, `about ${KRESNA.ignitionOffsetKm} km outside the real scar`],
      [
        'fitted runs',
        report,
        `${en(KRESNA.fittedRuns)} engine runs: ${KRESNA.fittedGpuSeconds} s of engine time on the GPU, ${en(KRESNA.fittedCpuSeconds)} s on the CPU`,
      ],
      ['fitted', report, `**${en(KRESNA.fittedJaccard, 2)}**`],
      ['uncertainty', report, `about ${KRESNA.areaUncertaintyPercent} percent`],
      ['plausibility', read(SOURCES.plausibility), 'about 12 s'],
      ['validation', validation, '**0.110** at 0.5 (wind toward 90°)'],
    ];
    for (const row of SPEED.rows) {
      cases.push([
        `speed row ${row.landscape} ${row.wind}`,
        report,
        `| ${row.wind} m/s | ${row.cpu.toFixed(2)} s | ${row.gpu.toFixed(3)} s | **${row.speedup.toFixed(1)}×** |`,
      ]);
    }
    // Test definitions: the report's dated table, and the total of the readiness list.
    const counts = report.split('\n').filter((line) => /^\| [^|]*\(`[^|]*`\) \|/.test(line));
    const tested = TESTS.rows.map(({ count }) => count);
    expect(counts.map((line) => Number(line.split('|').at(-2)?.trim()))).toEqual(tested);
    cases.push(
      [
        'engine split',
        report,
        `${TESTS.engineCpu} on the CPU, ${TESTS.engineGpu} on the GPU (${TESTS.engineEquivalence} of them compare`,
      ],
      ['axe', report, `Playwright, ${TESTS.axe} of them with axe`],
      ['total', read('docs/submission/readiness.md'), `${TESTS.total} test definitions`],
      ['history', report, `keeps the last five runs`],
    );
    expect(tested.reduce((sum, count) => sum + count, 0)).toBe(TESTS.total);
    expect(MODEL.historyRuns).toBe(5);
    const lengths = read('web/src/App.tsx');
    for (const steps of MODEL.lengths)
      cases.push([`length ${steps}`, lengths, `steps: ${steps} }`]);
    for (const [name, text, needle] of cases) {
      expect(text, `${name}: "${needle}" is not in its source`).toContain(needle);
    }
  });

  it('cites files that exist', () => {
    for (const path of Object.values(SOURCES)) expect(() => read(path)).not.toThrow();
    expect(sourceUrl('report')).toBe(
      'https://github.com/velislav088/WildfireBG/blob/main/docs/report/report.md',
    );
  });
});

describe('the frame', () => {
  it('marks the current page, offers the next one and skips to the content', async () => {
    window.history.pushState(null, '', '/how-it-works');
    render(<Learn page="how" />);
    expect(
      await screen.findByRole('heading', { level: 1, name: 'How the model works' }),
    ).toBeInTheDocument();
    const nav = screen.getByRole('navigation', { name: 'About the app' });
    expect(within(nav).getByRole('link', { name: 'How it works' })).toHaveAttribute(
      'aria-current',
      'page',
    );
    expect(within(nav).getByRole('link', { name: 'Guide' })).not.toHaveAttribute('aria-current');
    const onward = screen.getByRole('navigation', { name: 'Continue reading' });
    expect(within(onward).getByRole('link', { name: /Previous\s*Guide/ })).toHaveAttribute(
      'href',
      '/guide',
    );
    expect(
      within(onward).getByRole('link', { name: /Next\s*Method and validation/ }),
    ).toHaveAttribute('href', '/method');
    expect(screen.getByRole('link', { name: 'Skip to the content' })).toHaveAttribute(
      'href',
      '#learn-main',
    );
    expect(screen.getByRole('main')).toHaveAttribute('id', 'learn-main');
    expect(document.title).toBe('WildfireBG: How it works');
  });

  it('changes page without a reload', async () => {
    window.history.pushState(null, '', '/guide');
    const { rerender } = render(<Learn page="guide" />);
    await screen.findByRole('heading', { level: 1, name: 'How to use the map' });
    await userEvent.click(screen.getByRole('link', { name: /Next\s*How it works/ }));
    expect(window.location.pathname).toBe('/how-it-works');
    rerender(<Learn page="how" />);
    expect(
      await screen.findByRole('heading', { level: 1, name: 'How the model works' }),
    ).toBeInTheDocument();
  });
});

describe('the pages', () => {
  it('guide: seven steps, what it is not, and the meaning of the numbers, in both languages', async () => {
    render(<Guide />);
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('How to use the map');
    const steps = screen.getByRole('heading', { level: 2, name: 'Step by step' })
      .parentElement as HTMLElement;
    expect(within(steps).getAllByRole('heading', { level: 3 })).toHaveLength(7);
    expect(screen.getByText(/It is not a forecast\./)).toBeInTheDocument();
    expect(screen.getByText(/It is not an official tool\./)).toBeInTheDocument();
    expect(screen.getByText(/from 0 to 30\./)).toBeInTheDocument();
    expect(screen.getByText(/100, 400 or 1,000 steps/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'What has been checked, and how' })).toHaveAttribute(
      'href',
      '/method',
    );
    await act(async () => {
      await i18n.changeLanguage('bg');
    });
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
      'Как да използвате картата',
    );
    expect(screen.getByText(/То не е прогноза\./)).toBeInTheDocument();
    expect(screen.getByText(/100, 400 или 1000 стъпки/)).toBeInTheDocument();
  });

  it('how it works: the model, the toy ensemble and the parts of the system', async () => {
    const { container } = render(<HowItWorks />);
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('How the model works');
    expect(screen.getByText(/chance of 0\.135 per step, and about 0\.21/)).toBeInTheDocument();
    expect(screen.getByText(/never above 0\.95/)).toBeInTheDocument();
    // The toy ensemble: three fires and their share, all drawn, none empty.
    const toys = container.querySelectorAll('svg.learn-toy');
    expect(toys).toHaveLength(4);
    for (const toy of toys) expect(toy.querySelectorAll('rect').length).toBeGreaterThan(5);
    expect(screen.getAllByRole('heading', { level: 3 })).toHaveLength(5);
    expect(screen.getByText('5.15 s')).toBeInTheDocument();
    expect(screen.getByText('0.383 s')).toBeInTheDocument();
    await act(async () => {
      await i18n.changeLanguage('bg');
    });
    expect(screen.getByText('5,15 s')).toBeInTheDocument();
    expect(screen.getByText(/метод „Монте Карло“/)).toBeInTheDocument();
  });

  it('method: tables, the Kresna result as it came out, and a source under each part', async () => {
    render(<Method />);
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Method and validation');
    const tables = screen.getAllByRole('table');
    expect(tables).toHaveLength(3);
    expect(within(tables[0]).getAllByRole('row')).toHaveLength(6);
    expect(within(tables[1]).getByRole('cell', { name: '13.4×' })).toBeInTheDocument();
    expect(
      screen.getByText(/The main run scored 0\.00; the best planned run 0\.11/),
    ).toBeInTheDocument();
    expect(screen.getByText(/This is a poor match, not a validation\./)).toBeInTheDocument();
    expect(screen.getByText(/2,175\.6 ha/)).toBeInTheDocument();
    const sources = screen.getAllByRole('link', { name: /^docs\// });
    expect(sources.map((link) => link.textContent)).toEqual([
      SOURCES.benchmarks,
      SOURCES.report,
      SOURCES.validation,
      SOURCES.plausibility,
      SOURCES.report,
      SOURCES.testing,
      SOURCES.spreadModel,
    ]);
    await act(async () => {
      await i18n.changeLanguage('bg');
    });
    expect(screen.getByText(/2175,6 ha/)).toBeInTheDocument();
    expect(screen.getByText(/Това е слабо съвпадение, а не валидиране\./)).toBeInTheDocument();
  });
});
