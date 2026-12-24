// SPDX-License-Identifier: GPL-3.0-or-later
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Home from '../home/Home';
import NotFound from '../home/NotFound';
import HomeRelief from '../home/HomeRelief';
import { DEMO, FACTS, LINKS } from '../home/content';
import { CALIBRATION_REPORT, formatMoment } from '../map/moment';
import { RELIEF_LANDSCAPES } from '../three/cells';
import type { TerrainProps } from '../three/Terrain';
import type { Land, LandMeta } from '../three/land';
import { routeOf, useRoute } from '../router';
import i18n from '../i18n';

// The relief itself needs a canvas; what is tested here is what the home page asks it for.
const relief = vi.hoisted(() => ({ props: null as TerrainProps | null }));
vi.mock('../three/Terrain', () => ({
  default: (props: TerrainProps) => {
    relief.props = props;
    return <div role="img" aria-label={props.label} />;
  },
}));

afterEach(async () => {
  window.history.pushState(null, '', '/');
  await i18n.changeLanguage('en');
});

const report = readFileSync(resolve(__dirname, '../../../docs/report/report.md'), 'utf8');
const plain = (value: number, digits = 0): string =>
  new Intl.NumberFormat('en', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value);

it('uses only numbers that are in the report, with the same value', () => {
  const cases: [string, string][] = [
    ['members', `${plain(FACTS.members)} members`],
    ['speedup low', plain(FACTS.speedupLow, 1)],
    ['speedup high', plain(FACTS.speedupHigh, 1)],
    ['equivalence runs', `${plain(FACTS.equivalenceRuns)} runs`],
    ['predicted low', plain(FACTS.predictedLowHa)],
    ['predicted high', plain(FACTS.predictedHighHa)],
    ['observed', `${plain(FACTS.observedHa)} ha`],
    ['primary overlap', plain(FACTS.overlapPrimary, 2)],
    ['best overlap', plain(FACTS.overlapBest, 2)],
  ];
  for (const [name, needle] of cases) {
    expect(report, `${name}: "${needle}" is not in docs/report/report.md`).toContain(needle);
  }
});

it('names the model its speed was measured on', () => {
  const benchmarks = readFileSync(resolve(__dirname, '../../../docs/model/benchmarks.md'), 'utf8');
  expect(benchmarks).toContain(`model ${FACTS.earlierModel}-provisional`);
});

it('says that the calibrated model failed its test on the real fire', async () => {
  const validation = readFileSync(resolve(__dirname, '../../../docs/model/validation.md'), 'utf8');
  expect(validation).toContain(
    `${FACTS.retestHits} of the ${FACTS.retestDetections} later satellite detections`,
  );
  render(<Home />);
  expect(
    screen.getByText(
      /the calibrated model failed: .* reached 16 of 96 later satellite detections.* fuel map was made partly from images after the fire/,
    ),
  ).toBeInTheDocument();
  await i18n.changeLanguage('bg');
  expect(
    await screen.findByText(
      /калибрираният модел не издържа: .* достигна 16 от 96 по-късни сателитни засичания.* Картата на горивата е направена отчасти по изображения след пожара/,
    ),
  ).toBeInTheDocument();
});

it('shows the disclaimer, the steps and the facts in English and Bulgarian', async () => {
  render(<Home />);
  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
    'Where could a wildfire spread?',
  );
  expect(screen.getByText('An educational model, not an official forecast.')).toBeInTheDocument();
  expect(screen.getAllByRole('listitem').length).toBeGreaterThanOrEqual(3);
  // The speed-up is from the synthetic test landscapes, and the text says so (T-095).
  expect(
    screen.getByText(/^On synthetic test landscapes, .* 9\.8 to 13\.4 times faster/),
  ).toBeInTheDocument();
  expect(screen.getByText(/2,700 to 3,200 hectares against 2,175 observed/)).toBeInTheDocument();
  expect(screen.getByText(/overlap score was 0\.00/)).toBeInTheDocument();
  await i18n.changeLanguage('bg');
  expect(await screen.findByText('Учебен модел, не официална прогноза.')).toBeInTheDocument();
  expect(
    screen.getByText(/^На синтетични тестови терени .*от 9,8 до 13,4 пъти/),
  ).toBeInTheDocument();
});

it('links to the map and to the repository documents', () => {
  render(<Home />);
  expect(screen.getByRole('link', { name: 'Open the map' })).toHaveAttribute('href', '/map');
  expect(screen.getByRole('link', { name: 'Source code' })).toHaveAttribute('href', LINKS.source);
  expect(screen.getByRole('link', { name: 'Project report' })).toHaveAttribute(
    'href',
    LINKS.report,
  );
  // The API's own documentation is a server page, so a plain link and not a client route.
  expect(screen.getByRole('link', { name: 'API documentation' })).toHaveAttribute('href', '/docs');
});

it('routes each known path to its page and every other path to the not-found page', () => {
  expect(routeOf('/map')).toBe('map');
  expect(routeOf('/map/')).toBe('map');
  expect(routeOf('/')).toBe('home');
  expect(routeOf('')).toBe('home');
  expect(routeOf('/index.html')).toBe('home');
  expect(routeOf('/anything')).toBe('notFound');
  expect(routeOf('/mapping')).toBe('notFound');
  expect(routeOf('/cluster')).toBe('cluster');
  expect(routeOf('/cluster/')).toBe('cluster');
  expect(routeOf('/clusters')).toBe('notFound');
});

it('says a page was not found, in English and Bulgarian, with a way home', async () => {
  render(<NotFound />);
  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Page not found');
  expect(document.title).toBe('WildfireBG: Page not found');
  expect(screen.getByRole('link', { name: 'Go to the home page' })).toHaveAttribute('href', '/');
  expect(screen.getByRole('link', { name: 'Open the map' })).toHaveAttribute('href', '/map');
  await i18n.changeLanguage('bg');
  expect(
    await screen.findByRole('heading', { level: 1, name: 'Страницата не е намерена' }),
  ).toBeInTheDocument();
  expect(document.title).toBe('WildfireBG: Страницата не е намерена');
});

it('changes page without a reload when the link is clicked', async () => {
  function Probe(): JSX.Element {
    return <p>{useRoute()}</p>;
  }
  render(
    <>
      <Probe />
      <Home />
    </>,
  );
  expect(screen.getByText('home', { selector: 'p' })).toBeInTheDocument();
  await userEvent.click(screen.getByRole('link', { name: 'Open the map' }));
  expect(window.location.pathname).toBe('/map');
  expect(screen.getByText('map', { selector: 'p' })).toBeInTheDocument();
});

describe('the figure: the demo run of the live model (WIL-199)', () => {
  const meta = JSON.parse(
    readFileSync(resolve(__dirname, '../../public/terrain/kresna-demo/meta.json'), 'utf8'),
  ) as LandMeta;
  const show = (demo: LandMeta['demo']): void => {
    render(<HomeRelief format={(value) => plain(value)} />);
    act(() => relief.props!.onReady!({ meta: { ...meta, demo } } as Land, 'flat'));
  };
  const reduceMotion = (): void => {
    vi.spyOn(window, 'matchMedia').mockReturnValue({ matches: true } as MediaQueryList);
  };
  afterEach(() => vi.restoreAllMocks());

  it('states the numbers of the baked run', () => {
    expect(DEMO).toEqual({
      members: meta.demo.size,
      windSpeed: meta.wind.speed_ms,
      windToward: meta.wind.toward_deg,
      hours: meta.demo.horizon_min! / 60,
    });
    render(<HomeRelief format={(value) => plain(value)} />);
    expect(
      screen.getByText(/500 simulated fires, wind 6 m\/s toward 225°, 3 hours\./),
    ).toBeInTheDocument();
  });

  it('links its approximate time to the calibration report (ADR-0029, item 12)', async () => {
    render(<HomeRelief format={(value) => plain(value)} />);
    expect(screen.getByRole('link', { name: 'Calibration report' })).toHaveAttribute(
      'href',
      CALIBRATION_REPORT,
    );
    await act(async () => {
      await i18n.changeLanguage('bg');
    });
    expect(screen.getByRole('link', { name: 'Доклад за калибрирането' })).toBeInTheDocument();
  });

  it('loads the 0.4 bake, which is not a landscape of the map', () => {
    render(<HomeRelief format={(value) => plain(value)} />);
    expect(relief.props!.land).toBe('kresna-demo');
    expect(RELIEF_LANDSCAPES).toEqual(['kresna']);
  });

  it('ends at the time the bake states, with its own step length', () => {
    reduceMotion();
    show(meta.demo);
    const moment = formatMoment(1800, 1800, 6);
    expect(moment).toContain('≈ 3 h');
    expect(screen.getByText(moment)).toBeInTheDocument();
    expect(screen.getByRole('slider')).toHaveValue('1800');
    expect(relief.props!.layers.step).toBe(1800);
  });

  it('follows another step length when the bake states one', () => {
    reduceMotion();
    show({ ...meta.demo, time_step_s: 4 });
    expect(formatMoment(1800, 1800, 4)).toContain('≈ 2 h');
    expect(screen.getByText(formatMoment(1800, 1800, 4))).toBeInTheDocument();
  });

  it('names the earlier model for the equal maps, and the tolerance of the live one', async () => {
    render(<Home />);
    expect(
      screen.getByText(/in 15 test runs of the earlier model 0\.2 .* at most 0\.01/),
    ).toBeInTheDocument();
    await act(async () => {
      await i18n.changeLanguage('bg');
    });
    expect(
      screen.getByText(/в 15 тестови изпълнения с по-ранния модел 0\.2 .* най-много 0,01/),
    ).toBeInTheDocument();
  });

  it('shows steps only when the bake states no step length', () => {
    reduceMotion();
    show({ ...meta.demo, time_step_s: undefined });
    expect(screen.getByText(formatMoment(1800, 1800, null))).toBeInTheDocument();
    expect(screen.queryByText(/≈/)).not.toBeInTheDocument();
  });

  it('says the 2017 comparison used the earlier model, in both languages', async () => {
    render(<Home />);
    expect(screen.getByText(/The comparison used the earlier model 0\.2/)).toBeInTheDocument();
    await act(async () => {
      await i18n.changeLanguage('bg');
    });
    expect(screen.getByText(/Сравнението е направено с по-ранния модел 0\.2/)).toBeInTheDocument();
  });
});
