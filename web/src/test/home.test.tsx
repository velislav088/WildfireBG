// SPDX-License-Identifier: GPL-3.0-or-later
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { afterEach, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Home from '../home/Home';
import { FACTS, LINKS } from '../home/content';
import { routeOf, useRoute } from '../router';
import i18n from '../i18n';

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
    ['wind speed', `${plain(FACTS.figureWindSpeed)} m/s`],
    ['wind direction', `${plain(FACTS.figureWindToward)}°`],
  ];
  for (const [name, needle] of cases) {
    expect(report, `${name}: "${needle}" is not in docs/report/report.md`).toContain(needle);
  }
});

it('shows the disclaimer, the steps and the facts in English and Bulgarian', async () => {
  render(<Home />);
  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
    'Where could a wildfire spread?',
  );
  expect(screen.getByText('An educational model, not an official forecast.')).toBeInTheDocument();
  expect(screen.getAllByRole('listitem').length).toBeGreaterThanOrEqual(3);
  expect(screen.getByText(/9\.8 to 13\.4 times faster/)).toBeInTheDocument();
  expect(screen.getByText(/2,700 to 3,200 hectares against 2,175 observed/)).toBeInTheDocument();
  expect(screen.getByText(/overlap score was 0\.00/)).toBeInTheDocument();
  await i18n.changeLanguage('bg');
  expect(await screen.findByText('Учебен модел, не официална прогноза.')).toBeInTheDocument();
  expect(screen.getByText(/от 9,8 до 13,4 пъти/)).toBeInTheDocument();
});

it('links to the map and to the repository documents', () => {
  render(<Home />);
  expect(screen.getByRole('link', { name: 'Open the map' })).toHaveAttribute('href', '/map');
  expect(screen.getByRole('link', { name: 'Source code' })).toHaveAttribute('href', LINKS.source);
  expect(screen.getByRole('link', { name: 'Project report' })).toHaveAttribute(
    'href',
    LINKS.report,
  );
});

it('routes /map to the map and everything else to the home page', () => {
  expect(routeOf('/map')).toBe('map');
  expect(routeOf('/map/')).toBe('map');
  expect(routeOf('/')).toBe('home');
  expect(routeOf('/anything')).toBe('home');
  expect(routeOf('/mapping')).toBe('home');
  expect(routeOf('/cluster')).toBe('cluster');
  expect(routeOf('/cluster/')).toBe('cluster');
  expect(routeOf('/clusters')).toBe('home');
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
