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
import { MAX_HORIZON_MIN } from '../map/duration';
import { CALIBRATION_REPORT } from '../map/moment';
import {
  CALIBRATION,
  DEFINITIONS,
  EQUIVALENCE,
  KRESNA,
  MEASURED_MODEL,
  RETEST,
  MODEL,
  SOURCES,
  SPEED,
  TESTS,
  sourceUrl,
} from '../learn/facts';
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
  it('maps the reading paths to their pages, with or without a trailing slash', () => {
    expect(routeOf('/guide')).toBe('guide');
    expect(routeOf('/how-it-works/')).toBe('how');
    expect(routeOf('/method')).toBe('method');
    expect(routeOf('/kresna/')).toBe('kresna');
    expect(routeOf('/map')).toBe('map');
    expect(routeOf('/cluster')).toBe('cluster');
    expect(routeOf('/')).toBe('home');
    expect(routeOf('/Guide')).toBe('notFound');
    expect(routeOf('/constructor')).toBe('notFound');
  });
});

// Numbers. Three guards together: (1) every value in facts.ts is in its source file; (2) every
// value a page shows is rendered from facts.ts, in English and Bulgarian; (3) no locale string of
// the pages holds a digit of its own, so a number cannot be typed into the text and drift.
const WORDS: Record<number, string> = { 5: 'five', 11: 'eleven' };
const word = (value: number): string => WORDS[value] ?? `(no word for ${value})`;
const longDate = (iso: string, language = 'en-GB'): string =>
  new Intl.DateTimeFormat(language, {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(new Date(iso));
const list = (values: readonly number[]): string =>
  `${values.slice(0, -1).join(', ')} and ${values[values.length - 1]}`;

describe('numbers', () => {
  it('every value in facts.ts is in its source file, with the same value', () => {
    const report = read(SOURCES.report);
    const benchmarks = read(SOURCES.benchmarks);
    const validation = read(SOURCES.validation);
    const spreadModel = read(SOURCES.spreadModel);
    const cases: [string, string, string][] = [
      ['cell size', report, `(${en(MODEL.cellMetres)} m on the real tile)`],
      [
        'grid',
        report,
        `${en(MODEL.gridCells)} × ${en(MODEL.gridCells)} cells of ${MODEL.cellMetres} m`,
      ],
      ['neighbours', report, `among its ${en(MODEL.neighbours)} neighbours`],
      ['fuel classes', report, `${word(MODEL.fuelClasses)} fuel classes`],
      ['cap', report, `\`max_ignition_probability\` ${en(MODEL.maxProbability, 2)}`],
      ['grass calm', spreadModel, `p = ${en(MODEL.grassCalm, 3)} per step`],
      [
        'grass wind',
        spreadModel,
        `about ${en(MODEL.grassWind, 2)} with a ${en(MODEL.grassWindSpeed)} m/s`,
      ],
      ['members', report, `(${en(MODEL.members)} in the web app`],
      [
        'example',
        report,
        `burned in ${MODEL.exampleBurned} of ${MODEL.exampleOf} members has probability ${(MODEL.examplePercent / 100).toFixed(2)}`,
      ],
      [
        'wind range',
        read('web/src/i18n/locales/en/common.json'),
        `${MODEL.windMin} to ${MODEL.windMax} m/s`,
      ],
      ['undo', read('web/DESIGN.md'), `for ${MODEL.undoSeconds} s`],
      ['history', report, `keeps the last ${word(MODEL.historyRuns)} runs`],
      ['runs', report, `All ${EQUIVALENCE.runs} runs gave identical maps`],
      [
        'seeds',
        report,
        `each with seeds ${list(EQUIVALENCE.seeds)} and ${EQUIVALENCE.members} members`,
      ],
      ['tolerance', report, `≤ ${en(EQUIVALENCE.tolerance, 2)}`],
      ['difference', report, `maximum difference ${EQUIVALENCE.maxDifference}`],
      [
        'broken',
        benchmarks,
        `differences of ${en(EQUIVALENCE.brokenLow, 2)} to ${en(EQUIVALENCE.brokenHigh, 2)}`,
      ],
      ['broken change', report, `deliberate ${EQUIVALENCE.brokenChangePercent} %`],
      ['benchmark set-up', report, `${SPEED.steps} steps, median of ${SPEED.runsForMedian} runs`],
      ['speed-up low', read('web/src/home/content.ts'), `speedupLow: ${SPEED.speedupLow}`],
      ['speed-up high', read('web/src/home/content.ts'), `speedupHigh: ${SPEED.speedupHigh}`],
      [
        'figure',
        report,
        `| ${SPEED.figureWind} m/s | ${SPEED.cpuSeconds.toFixed(2)} s | ${SPEED.gpuSeconds.toFixed(3)} s |`,
      ],
      ['app engine gpu', report, `took ${SPEED.appEngineGpu} s`],
      ['app engine cpu', report, `against ${SPEED.appEngineCpu} s on the CPU`],
      ['app browser', report, `waited ${SPEED.appBrowserGpu} s against ${SPEED.appBrowserCpu} s`],
      ['model of the benchmarks', benchmarks, `model ${MEASURED_MODEL}-provisional`],
      [
        'model of the back-test',
        read('docs/model/validation.md'),
        `\`${MEASURED_MODEL}-provisional\`, \`--device cpu\``,
      ],
      [
        'model of the relief',
        read('scripts/docs/bake_deck_data.py'),
        `spread_model-${KRESNA.modelVersion}.yaml`,
      ],
      ['year', report, `Kresna ${KRESNA.year} burned area`],
      ['observed', report, `**${en(KRESNA.observedHa, 1)} ha**`],
      ['reference', report, `${en(KRESNA.referenceHa)} ha |`],
      ['threshold shift', report, `by about ${KRESNA.thresholdShiftHa} ha`],
      ['planned', report, `${word(KRESNA.plannedRuns)} runs whose settings were written down`],
      [
        'primary run',
        report,
        `${KRESNA.primaryWind} m/s wind toward ${KRESNA.primaryToward}° and ${KRESNA.primarySteps} steps`,
      ],
      [
        'primary',
        report,
        `**${en(KRESNA.primaryJaccard, 2)}** at the ${KRESNA.threshold} threshold`,
      ],
      ['best', report, `**${en(KRESNA.bestJaccard, 2)}** (wind toward ${KRESNA.bestToward}°)`],
      [
        'best, validation',
        validation,
        `**${KRESNA.bestJaccard.toFixed(3)}** at ${KRESNA.threshold} (wind toward ${KRESNA.bestToward}°)`,
      ],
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
      [
        'fitted',
        report,
        `**${en(KRESNA.fittedJaccard, 2)}** at the\n${KRESNA.threshold} threshold`,
      ],
      ['uncertainty', report, `about ${KRESNA.areaUncertaintyPercent} percent`],
      // The second test (validation.md, Part 4).
      ['retest model', validation, `Model \`${RETEST.modelVersion}-calibrated\`, engine`],
      ['retest date', validation, `Part 4: back-test v2 (${longDate(RETEST.date)})`],
      ['retest hits', validation, `${RETEST.hits} of the ${RETEST.detections} later satellite`],
      ['retest hours', validation, `Over ${RETEST.hours} hours`],
      [
        'retest hit rate to pass',
        validation,
        `where the pass mark is ${en(RETEST.passHitRate, 2)}`,
      ],
      ['retest overlap', validation, `a Jaccard index of **${en(RETEST.jaccard, 3)}**`],
      ['retest overlap to pass', validation, `where the pass mark is ${en(RETEST.passJaccard, 2)}`],
      [
        'no spread',
        validation,
        `scores better on both: ${RETEST.noSpreadHits} detections and ${en(RETEST.noSpreadJaccard, 3)}`,
      ],
      ['overpass', validation, `At 00:49 UTC, ${RETEST.overpassHours} hours after`],
      ['overpass reach', validation, `reached ${en(RETEST.overpassReachKm, 2)} km from that cell`],
      [
        'overpass hits',
        validation,
        `touched ${RETEST.overpassHits} of the ${RETEST.overpassDetections} footprints`,
      ],
      [
        'retest wind',
        validation,
        `${RETEST.windHoursBelow} of the ${RETEST.windHours} hourly values are below ${CALIBRATION.windMin} m/s`,
      ],
      [
        'fuel map of the first test',
        validation,
        `| Fuel map | ${KRESNA.fuelYear}, after the fire |`,
      ],
      [
        'fuel map of the retest',
        validation,
        `| ${RETEST.fuelYear}, made partly from images after the fire |`,
      ],
      // What the speed is calibrated for (ADR-0029).
      [
        'wind height',
        read(SOURCES.realTime),
        `One wind reference: the ${CALIBRATION.windHeight} m open wind`,
      ],
      [
        'calibrated wind',
        read(SOURCES.realTime),
        `That is ${CALIBRATION.windHeight} m wind from ${CALIBRATION.windMin} to ${CALIBRATION.windMax} m/s`,
      ],
      ['calibrated slope', read(SOURCES.realTime), `10° and ${CALIBRATION.slopeMax}° uphill`],
      ['cutoff', read(SOURCES.realTime), `0.8 cells per step, ${CALIBRATION.cutoff} m/min`],
      ['downhill', read(SOURCES.realTime), 'downhill spread is not calibrated'],
      ['steep kresna', read(SOURCES.calibration), `| ${CALIBRATION.steepKresnaPercent} % |`],
    ];
    // The test table is a dated snapshot of docs/testing.md (T-095). readiness.md quotes the same
    // snapshot, every row, in one sentence; the report keeps its own, earlier table.
    const readiness = read('docs/submission/readiness.md');
    const count = (id: string): number => TESTS.rows.find((row) => row.id === id)?.count ?? NaN;
    const day = new Intl.DateTimeFormat('en-GB', {
      day: 'numeric',
      month: 'long',
      timeZone: 'UTC',
    }).format(new Date(TESTS.date));
    cases.push(
      [
        'tests snapshot',
        readiness,
        `${TESTS.total} test definitions on ${day}, as on the method page: ` +
          `${count('engine')} engine (${TESTS.engineCpu} on the CPU, ${TESTS.engineGpu} on the GPU, ` +
          `${TESTS.engineEquivalence} of them compare the two), ${count('api')} API, ` +
          `${count('web')} web, ${count('e2e')} browser (${TESTS.axe} of them with axe), ` +
          `${count('deploy')} deployment, ${count('scripts')} scripts`,
      ],
      ['axe, readiness', readiness, `axe checks in ${TESTS.axe} browser tests`],
    );
    expect(EQUIVALENCE.runs).toBe(EQUIVALENCE.scenarios.length * EQUIVALENCE.seeds.length);
    // The speed table: every row, and no other row.
    const speedRows = report
      .split('\n')
      .filter((line) => / m\/s \| [\d.]+ s \| [\d.]+ s \| \*\*/.test(line));
    expect(speedRows).toHaveLength(SPEED.rows.length);
    for (const row of SPEED.rows) {
      cases.push([
        `speed row ${row.landscape} ${row.wind}`,
        report,
        `| ${row.wind} m/s | ${row.cpu.toFixed(2)} s | ${row.gpu.toFixed(3)} s | **${row.speedup.toFixed(1)}×** |`,
      ]);
    }
    const lows = SPEED.rows.map((row) => row.speedup);
    expect([Math.min(...lows), Math.max(...lows)]).toEqual([SPEED.speedupLow, SPEED.speedupHigh]);
    // The test table: the rows add up to the total, and the engine row to its two parts.
    const tested = TESTS.rows.map(({ count }) => count);
    expect(tested.reduce((sum, count) => sum + count, 0)).toBe(TESTS.total);
    expect(TESTS.engineCpu + TESTS.engineGpu).toBe(count('engine'));
    // The longest simulated time is the run form's cap (ADR-0029, item 10).
    cases.push([
      'horizon cap',
      read('web/src/map/duration.ts'),
      `MAX_HORIZON_MIN = ${MODEL.horizonMaxMin};`,
    ]);
    expect(MODEL.horizonMaxMin).toBe(MAX_HORIZON_MIN);
    // The steep shares, each on its landscape's row of calibration.md.
    const rows = read(SOURCES.calibration).split('\n');
    for (const [landscape, percent] of [
      ['kresna', CALIBRATION.steepKresnaPercent],
      ['synthetic-01', CALIBRATION.steepSyntheticPercent],
    ] as const) {
      const row = rows.find((line) => line.startsWith(`| ${landscape} |`));
      expect(row, `${landscape} row`).toMatch(new RegExp(`\\| ${percent} % \\|$`));
    }
    for (const [name, text, needle] of cases) {
      expect(text, `${name}: "${needle}" is not in its source`).toContain(needle);
    }
  });

  it('no locale string of the pages holds a number of its own', () => {
    // Product names that contain digits are names, not numbers.
    const names = /RTX 5050|GTX 1660|Ryzen 7 260|Sentinel-2|ERA5/g;
    const strings = (value: unknown, path: string, out: [string, string][]): [string, string][] => {
      if (typeof value === 'string') out.push([path, value]);
      else if (value && typeof value === 'object')
        for (const [key, child] of Object.entries(value)) strings(child, `${path}.${key}`, out);
      return out;
    };
    for (const language of ['en', 'bg']) {
      for (const file of ['learn', 'guide', 'how', 'method', 'kresna']) {
        const parsed: unknown = JSON.parse(read(`web/src/i18n/locales/${language}/${file}.json`));
        for (const [path, text] of strings(parsed, `${language}/${file}`, [])) {
          const bare = text.replace(/\{\{\w+\}\}/g, '').replace(names, '');
          expect(bare, `${path} has a typed number; use a value from facts.ts`).not.toMatch(/\d/);
        }
      }
    }
  });

  const shown = (language: string) => {
    const f = (value: number, digits = 0): string =>
      new Intl.NumberFormat(language, {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      }).format(value);
    return {
      guide: [
        f(MODEL.windMin),
        f(MODEL.windMax),
        f(MODEL.horizonMaxMin / 60),
        f(MODEL.members),
        f(MODEL.undoSeconds),
        f(MODEL.historyRuns),
        `${f(MODEL.examplePercent)}%`,
        f(MODEL.exampleBurned),
        f(MODEL.exampleOf),
        ...DEFINITIONS.compass.map((value) => `${f(value)}°`),
        `${f(DEFINITIONS.east)}°`,
        f(DEFINITIONS.hectareSide),
        ...DEFINITIONS.legend.map((value) => `${f(value)}%`),
      ],
      how: [
        f(MODEL.cellMetres),
        `${f(MODEL.gridCells)} × ${f(MODEL.gridCells)}`,
        f(MODEL.fuelClasses),
        f(MODEL.neighbours),
        f(MODEL.maxProbability, 2),
        f(MODEL.grassCalm, 3),
        f(MODEL.grassWind, 2),
        `${f(MODEL.grassWindSpeed)} m/s`,
        f(MODEL.members),
        `${f(SPEED.cpuSeconds, 2)} s`,
        `${f(SPEED.gpuSeconds, 3)} s`,
        `${f(SPEED.figureWind)} m/s`,
        f(SPEED.rows.length),
        f(SPEED.steps),
        f(SPEED.speedupLow, 1),
        f(SPEED.speedupHigh, 1),
      ],
      method: [
        f(SPEED.speedupLow, 1),
        f(SPEED.speedupHigh, 1),
        f(EQUIVALENCE.scenarios.length),
        f(EQUIVALENCE.seeds.length),
        f(EQUIVALENCE.runs),
        f(EQUIVALENCE.members),
        f(EQUIVALENCE.tolerance, 2),
        `${f(EQUIVALENCE.brokenChangePercent)}%`,
        f(EQUIVALENCE.brokenLow, 2),
        f(EQUIVALENCE.brokenHigh, 2),
        `${f(MODEL.gridCells)} × ${f(MODEL.gridCells)}`,
        f(SPEED.steps),
        f(SPEED.runsForMedian),
        ...SPEED.rows.flatMap((row) => [
          `${f(row.wind)} m/s`,
          `${f(row.cpu, 2)} s`,
          `${f(row.gpu, 3)} s`,
          f(row.speedup, 1),
        ]),
        `${f(SPEED.appEngineGpu, 2)} s`,
        `${f(SPEED.appEngineCpu, 2)} s`,
        `${f(SPEED.appBrowserGpu, 1)} s`,
        `${f(SPEED.appBrowserCpu, 1)} s`,
        String(KRESNA.year),
        `${f(KRESNA.observedHa, 1)} ha`,
        `${f(KRESNA.referenceHa)} ha`,
        `${f(KRESNA.thresholdShiftHa)} ha`,
        f(KRESNA.plannedRuns),
        `${f(KRESNA.primaryWind)} m/s`,
        `${f(KRESNA.primaryToward)}°`,
        f(KRESNA.primarySteps),
        f(KRESNA.primaryJaccard, 2),
        f(KRESNA.bestJaccard, 2),
        `${f(KRESNA.bestToward)}°`,
        f(KRESNA.threshold, 1),
        f(KRESNA.predictedLowHa),
        f(KRESNA.predictedHighHa),
        `${f(KRESNA.observedShortHa)} ha`,
        `${f(KRESNA.ignitionOffsetKm)} km`,
        f(KRESNA.fittedRuns),
        `${f(KRESNA.fittedGpuSeconds)} s`,
        `${f(KRESNA.fittedCpuSeconds)} s`,
        f(KRESNA.fittedJaccard, 2),
        `${f(KRESNA.areaUncertaintyPercent)}%`,
        String(KRESNA.fuelYear),
        String(RETEST.fuelYear),
        `${f(RETEST.windHoursBelow)} `,
        `${f(RETEST.windHours)} `,
        f(CALIBRATION.windMin),
        f(CALIBRATION.windMax),
        f(CALIBRATION.windHeight),
        `${f(CALIBRATION.slopeMax)}°`,
        f(CALIBRATION.cutoff),
        `${f(CALIBRATION.steepKresnaPercent)}%`,
        `${f(CALIBRATION.steepSyntheticPercent)}%`,
        ...TESTS.rows.map(({ count }) => f(count)),
        f(TESTS.engineCpu),
        f(TESTS.engineGpu),
        f(TESTS.engineEquivalence),
        f(TESTS.axe),
        f(TESTS.total),
        f(DEFINITIONS.overlapPerfect),
        f(DEFINITIONS.overlapNone),
      ],
    };
  };

  for (const language of ['en', 'bg'] as const) {
    it(`each page shows the values of facts.ts (${language})`, async () => {
      await act(async () => {
        await i18n.changeLanguage(language);
      });
      const expected = shown(language);
      for (const [name, Page] of [
        ['guide', Guide],
        ['how', HowItWorks],
        ['method', Method],
      ] as const) {
        const { container, unmount } = render(<Page />);
        const spaces = /[\u00a0\u202f]/g;
        const text = (container.textContent ?? '').replace(spaces, ' ');
        for (const value of expected[name]) {
          // A whole number, not part of a longer one: "5" is not found inside "500" or "0.5".
          const escaped = value.replace(spaces, ' ').replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
          expect(text, `${name} (${language}) does not show "${value}"`).toMatch(
            new RegExp(`(?<!\\d|\\d[.,])${escaped}${/\d$/.test(value) ? '(?!\\d|[.,]\\d)' : ''}`),
          );
        }
        unmount();
      }
    });
  }

  // The whole-page check above can be masked by the same number elsewhere on the page, so the
  // Method page's figures are also checked where they belong: in their paragraph, in order, and in
  // their table cell.
  for (const language of ['en', 'bg'] as const) {
    it(`method: each figure is in its own paragraph or cell (${language})`, async () => {
      await act(async () => {
        await i18n.changeLanguage(language);
      });
      const f = (value: number, digits = 0): string =>
        new Intl.NumberFormat(language, {
          minimumFractionDigits: digits,
          maximumFractionDigits: digits,
        }).format(value);
      const clean = (text: string | null): string => (text ?? '').replace(/[\u00a0\u202f]/g, ' ');
      const inOrder = (text: string, values: string[], what: string): void => {
        let from = 0;
        for (const value of values) {
          const at = text.indexOf(clean(value), from);
          expect(at, `${what} (${language}): "${value}" missing or out of order`).toBeGreaterThan(
            -1,
          );
          from = at + value.length;
        }
      };
      render(<Method />);
      inOrder(
        clean(screen.getByTestId('method-equal-text').textContent),
        [
          f(EQUIVALENCE.scenarios.length),
          f(EQUIVALENCE.seeds.length),
          f(EQUIVALENCE.runs),
          f(EQUIVALENCE.members),
          f(EQUIVALENCE.tolerance, 2),
        ],
        'equivalence',
      );
      inOrder(
        clean(screen.getByTestId('method-kresna-result').textContent),
        [
          f(KRESNA.primaryJaccard, 2),
          f(KRESNA.bestJaccard, 2),
          `${f(KRESNA.bestToward)}°`,
          f(KRESNA.predictedLowHa),
          f(KRESNA.predictedHighHa),
          f(KRESNA.observedShortHa),
          f(KRESNA.ignitionOffsetKm),
        ],
        'Kresna result',
      );
      inOrder(
        clean(screen.getByTestId('method-kresna-retest').textContent),
        [
          RETEST.modelVersion,
          f(RETEST.hours),
          f(RETEST.hits),
          f(RETEST.detections),
          f(RETEST.jaccard, 2),
          f(RETEST.passJaccard, 2),
          f(RETEST.noSpreadHits),
          f(RETEST.noSpreadJaccard, 2),
        ],
        'Kresna retest',
      );
      const cells = (caption: RegExp): string[][] =>
        within(screen.getByRole('table', { name: caption }))
          .getAllByRole('row')
          .slice(1)
          .map((row) =>
            within(row)
              .getAllByRole('cell')
              .map((cell) => clean(cell.textContent)),
          );
      const speed = cells(language === 'en' ? /RTX 5050 laptop GPU/ : /RTX 5050 за лаптоп/);
      expect(speed).toEqual(
        SPEED.rows.map((row) => [
          clean(`${f(row.wind)} m/s`),
          clean(`${f(row.cpu, 2)} s`),
          clean(`${f(row.gpu, 3)} s`),
          expect.stringContaining(f(row.speedup, 1)),
        ]),
      );
      const tests = cells(language === 'en' ? /Test definitions/ : /Дефиниции на тестове/);
      expect(tests).toEqual([...TESTS.rows.map(({ count }) => [f(count)]), [f(TESTS.total)]]);
    });
  }

  for (const language of ['en', 'bg'] as const) {
    it(`method: what the speed is calibrated for, in order, with the report link (${language})`, async () => {
      await act(async () => {
        await i18n.changeLanguage(language);
      });
      const f = (value: number): string => new Intl.NumberFormat(language).format(value);
      render(<Method />);
      const text = (screen.getByTestId('method-time-text').textContent ?? '').replace(
        /[\u00a0\u202f]/g,
        ' ',
      );
      let from = 0;
      for (const value of [
        f(CALIBRATION.windMin),
        f(CALIBRATION.windMax),
        f(CALIBRATION.windHeight),
        `${f(CALIBRATION.slopeMax)}°`,
      ]) {
        const at = text.indexOf(value, from);
        expect(at, `"${value}" missing or out of order`).toBeGreaterThan(-1);
        from = at + value.length;
      }
      expect(text).toContain('≈');
      const report = screen.getByRole('link', {
        name: language === 'en' ? 'Calibration report' : 'Доклад за калибрирането',
      });
      expect(report).toHaveAttribute('href', CALIBRATION_REPORT);
      expect(screen.getByText(i18n.t('method.time.downhill'))).toBeInTheDocument();
    });
  }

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
    expect(screen.getByText(/hours and minutes, up to 12 hours/)).toBeInTheDocument();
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
    expect(screen.getByText(/в часове и минути, до 12 часа/)).toBeInTheDocument();
  });

  it('how it works: the model, the toy ensemble and the parts of the system', async () => {
    const { container } = render(<HowItWorks />);
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('How the model works');
    expect(screen.getByText(/chance of 0\.016 per step, and about 0\.13/)).toBeInTheDocument();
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
    expect(screen.getByText(/Neither test validates the model\./)).toBeInTheDocument();
    expect(screen.getByText(/2,175\.6 ha/)).toBeInTheDocument();
    const sources = screen.getAllByRole('link', { name: /^docs\// });
    expect(sources.map((link) => link.textContent)).toEqual([
      SOURCES.benchmarks,
      SOURCES.report,
      SOURCES.validation,
      SOURCES.realTime,
      SOURCES.calibration,
      SOURCES.testing,
      SOURCES.spreadModel,
    ]);
    await act(async () => {
      await i18n.changeLanguage('bg');
    });
    expect(screen.getByText(/2175,6 ha/)).toBeInTheDocument();
    expect(
      screen.getByText(/Нито една от двете проверки не валидира модела\./),
    ).toBeInTheDocument();
  });
});

describe('the Kresna page (T-088)', () => {
  it('shows the observed and predicted areas and the three scores, from facts.ts', async () => {
    const { default: Kresna } = await import('../learn/Kresna');
    render(<Kresna />);
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(String(KRESNA.year));
    expect(screen.getByText(`${en(KRESNA.observedShortHa)} ha`)).toBeInTheDocument();
    expect(
      screen.getByText(`${en(KRESNA.predictedLowHa)} to ${en(KRESNA.predictedHighHa)} ha`),
    ).toBeInTheDocument();
    for (const value of [KRESNA.primaryJaccard, KRESNA.bestJaccard, KRESNA.fittedJaccard])
      expect(screen.getByText(en(value, 2))).toBeInTheDocument();
    // jsdom has no WebGL and no terrain files: the relief stays a labelled placeholder.
    expect(screen.getByRole('img', { name: /Relief of the Kresna Gorge/ })).toBeInTheDocument();
  });
});

describe('which model a page describes (WIL-199)', () => {
  it('labels the Kresna page as the earlier model, and keeps its own relief', async () => {
    const { default: Kresna } = await import('../learn/Kresna');
    render(<Kresna />);
    expect(screen.getAllByText(/earlier model 0\.3, before the calibration/i)).toHaveLength(2);
    await act(async () => {
      await i18n.changeLanguage('bg');
    });
    expect(screen.getAllByText(/по-ранният? модел 0\.3, преди калибрирането/i)).toHaveLength(2);
    // Terrain draws `kresna`, the 0.3 run, unless a page asks for another bake.
    expect(read('web/src/learn/Kresna.tsx')).not.toContain('kresna-demo');
    expect(read('web/src/three/Terrain.tsx')).toContain("land = 'kresna'");
  });

  it('names the model of each score on the Kresna page', async () => {
    const { default: Kresna } = await import('../learn/Kresna');
    render(<Kresna />);
    // validation.md: Part 2 (the planned runs) used 0.2, Part 3 (the fitted runs) used 0.3.
    expect(screen.getByTestId('kresna-models')).toHaveTextContent(
      /planned runs, their areas and their scores are from the earlier model 0\.2.*fitted runs are from the earlier model 0\.3/,
    );
    await act(async () => {
      await i18n.changeLanguage('bg');
    });
    expect(screen.getByTestId('kresna-models')).toHaveTextContent(
      /Планираните симулации, техните площи и оценки са от по-ранния модел 0\.2.*напаснатите след това – от по-ранния модел 0\.3/,
    );
  });

  it('names the model of each result on the method page, and says the live numbers are fitted', async () => {
    const { container } = render(<Method />);
    expect(
      screen.getByText(
        /the speed and the planned runs of the first Kresna test were measured with the earlier model 0\.2.*the Kresna runs fitted afterwards, with the earlier model 0\.3.*second Kresna test was made with the calibrated model 0\.4/,
      ),
    ).toBeInTheDocument();
    expect(screen.getByText(/fitted to published fire-spread models/)).toBeInTheDocument();
    expect(container.textContent).not.toMatch(/provisional/);
    await act(async () => {
      await i18n.changeLanguage('bg');
    });
    expect(container.textContent).not.toMatch(/временни/);
    expect(
      screen.getByText(
        /бързината и планираните симулации от първата проверка за Кресненското дефиле са измерени с по-ранния модел 0\.2, а нагодените впоследствие – с по-ранния модел 0\.3.*Втората проверка за Кресненското дефиле е направена с калибрирания модел 0\.4/,
      ),
    ).toBeInTheDocument();
  });

  it('says on the guide that the calibrated model failed the test', () => {
    render(<Guide />);
    expect(
      screen.getByText(/not validated\. .* the calibrated model failed on the 2017 Kresna fire/),
    ).toBeInTheDocument();
  });

  it('reports the failed test of the calibrated model on the Kresna page', async () => {
    const { default: Kresna } = await import('../learn/Kresna');
    render(<Kresna />);
    const inBoth = [
      [
        'The calibrated model failed a second test',
        /calibrated model 0\.4 was tested later and failed/,
        /reached 16 of 96 later satellite detections; a pass needed at least half\..* was 0\.06; a pass needed at least 0\.30\..* 26 detections and 0\.07/,
        /14 hours after .* reached 0\.95 km .* 4 of 35 detections/,
      ],
      [
        'Калибрираният модел не издържа втората проверка',
        /Калибрираният модел 0\.4 беше проверен по-късно и не издържа/,
        /достигна 16 от 96 по-късни сателитни засичания, а за успех беше нужна поне половината\..* е 0,06, а за успех беше нужно поне 0,30\..* 26 засичания и 0,07/,
        /14 часа след .* до 0,95 км .* 4 от 35 засичания/,
      ],
    ] as const;
    const check = ([title, lede, result, overpass]: (typeof inBoth)[number]): void => {
      expect(screen.getByRole('heading', { level: 2, name: title })).toBeInTheDocument();
      expect(screen.getByText(lede)).toBeInTheDocument();
      expect(screen.getByTestId('kresna-retest-result')).toHaveTextContent(result);
      expect(screen.getByText(overpass)).toBeInTheDocument();
    };
    check(inBoth[0]);
    await act(async () => {
      await i18n.changeLanguage('bg');
    });
    check(inBoth[1]);
  });

  it('never says that the calibrated model is untested, nor quotes the run with the later fuel map', () => {
    // validation.md: the run with the 2019 fuels (0.496) "must not be quoted as accuracy".
    for (const language of ['en', 'bg'])
      for (const file of ['home', 'guide', 'how', 'method', 'kresna'])
        expect(read(`web/src/i18n/locales/${language}/${file}.json`)).not.toMatch(
          /not yet been tested|още не е проверен|one comparison with a real fire|единственото сравнение/i,
        );
    expect(read('web/src/learn/facts.ts')).not.toMatch(/0\.496/);
  });

  it('says the speed figures on the other pages are of the earlier model', () => {
    render(<HowItWorks />);
    expect(screen.getByText(/One engine benchmark.*model 0\.2/)).toBeInTheDocument();
    expect(
      screen.getByText(/With the earlier model 0\.2 the maps were the same.* at most 0\.01/),
    ).toBeInTheDocument();
  });
});
