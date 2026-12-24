// SPDX-License-Identifier: GPL-3.0-or-later
// Kresna 2017 (T-088): the one real fire the model was compared with, shown on the relief of the
// Kresna tile. The observed burned area is drawn as a dashed line over the main run's burn
// probability (model 0.3, row 247, column 262, 6 m/s toward 225 degrees, 500 members, 400 steps), so
// the visitor sees the size match and the place miss that the scores describe. Every number is from
// src/learn/facts.ts, the same constants the Method page cites. The second test, of the live model,
// has no relief here: its numbers and the comparison figure are in validation.md, Part 4.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import i18n from '../i18n';
import en from '../i18n/locales/en/kresna.json';
import bg from '../i18n/locales/bg/kresna.json';
import { legendGradient } from '../map/colorRamp';
import Terrain, { type TerrainMode } from '../three/Terrain';
import { DEFINITIONS, KRESNA, MEASURED_MODEL, RETEST } from './facts';
import { Cite, useLongDate, useNumber } from './format';
import { Link } from '../router';

i18n.addResourceBundle('en', 'translation', en, true, true);
i18n.addResourceBundle('bg', 'translation', bg, true, true);

export default function Kresna(): JSX.Element {
  const { t } = useTranslation();
  const number = useNumber();
  const longDate = useLongDate();
  const [prediction, setPrediction] = useState(true);
  const [scar, setScar] = useState(true);
  const [mode, setMode] = useState<TerrainMode>('loading');
  // The year is a name, not a quantity: no thousands separator.
  const year = String(KRESNA.year);
  const scores = [
    { key: 'primary', value: KRESNA.primaryJaccard },
    { key: 'best', value: KRESNA.bestJaccard },
    { key: 'fitted', value: KRESNA.fittedJaccard },
  ] as const;

  return (
    <>
      <section className="learn-intro" aria-labelledby="kresna-title">
        <h1 id="kresna-title" className="home-title">
          {t('kresna.title', { year })}
        </h1>
        <p className="home-lede">
          {t('kresna.lede', { year, model: KRESNA.modelVersion, current: RETEST.modelVersion })}
        </p>
      </section>

      <section className="kresna-stage" aria-labelledby="kresna-map">
        <h2 id="kresna-map" className="visually-hidden">
          {t('kresna.figure.title')}
        </h2>
        <Terrain
          className="kresna-terrain"
          label={t('kresna.figure.alt', { year })}
          fallback={t('kresna.figure.fallback')}
          layers={{ step: prediction ? KRESNA.primarySteps : -1, scar, ignition: true }}
          onReady={(_, how) => setMode(how)}
        />
        <div className="kresna-controls">
          <fieldset className="kresna-layers">
            <legend>{t('kresna.figure.layers')}</legend>
            <label>
              <input
                type="checkbox"
                checked={prediction}
                onChange={(e) => setPrediction(e.target.checked)}
              />
              {t('kresna.figure.prediction')}
            </label>
            <label>
              <input type="checkbox" checked={scar} onChange={(e) => setScar(e.target.checked)} />
              {t('kresna.figure.scar', { year })}
            </label>
          </fieldset>
          <div className="learn-legend" role="img" aria-label={t('kresna.figure.legend')}>
            <span className="legend" style={{ background: legendGradient }} />
            <span className="legend-ticks">
              <span>{number(0)}%</span>
              <span>{number(100)}%</span>
            </span>
          </div>
          <p className="kresna-key">
            <span className="kresna-key-scar" aria-hidden="true" />
            {t('kresna.figure.scarKey', { year })}
          </p>
          <p className="kresna-key">
            <span className="kresna-key-ignition" aria-hidden="true" />
            {t('kresna.figure.ignitionKey')}
          </p>
          <p className="learn-caveat">
            {t('kresna.figure.caption', {
              speed: number(KRESNA.primaryWind),
              toward: number(KRESNA.primaryToward),
              steps: number(KRESNA.primarySteps),
              model: KRESNA.modelVersion,
            })}{' '}
            {mode === '3d' ? t('kresna.figure.drag') : null}
          </p>
        </div>
      </section>

      <section className="home-section" aria-labelledby="kresna-numbers">
        <h2 id="kresna-numbers">{t('kresna.numbers.title')}</h2>
        <dl className="kresna-numbers">
          <div>
            <dt>{t('kresna.numbers.observed')}</dt>
            <dd>{t('kresna.numbers.hectares', { value: number(KRESNA.observedShortHa) })}</dd>
          </div>
          <div>
            <dt>{t('kresna.numbers.predicted')}</dt>
            <dd>
              {t('kresna.numbers.range', {
                low: number(KRESNA.predictedLowHa),
                high: number(KRESNA.predictedHighHa),
              })}
            </dd>
          </div>
          <div>
            <dt>{t('kresna.numbers.offset')}</dt>
            <dd>{t('kresna.numbers.km', { value: number(KRESNA.ignitionOffsetKm) })}</dd>
          </div>
        </dl>
        <Cite source="report" />
      </section>

      <section className="home-section" aria-labelledby="kresna-overlap">
        <div className="learn-prose">
          <h2 id="kresna-overlap">{t('kresna.overlap.title')}</h2>
          <p>
            {t('kresna.overlap.text', {
              threshold: number(KRESNA.threshold, 1),
              perfect: number(DEFINITIONS.overlapPerfect),
              none: number(DEFINITIONS.overlapNone),
            })}
          </p>
        </div>
        <ul className="kresna-scores">
          {scores.map(({ key, value }) => (
            <li key={key}>
              <span className="kresna-score-label">
                {t(`kresna.overlap.${key}`, {
                  runs: number(KRESNA.plannedRuns),
                  fitted: number(KRESNA.fittedRuns),
                })}
              </span>
              <span className="kresna-score-bar" aria-hidden="true">
                <span style={{ width: `${Math.max(value * 100, 0.5)}%` }} />
              </span>
              <span className="kresna-score-value">{number(value, 2)}</span>
            </li>
          ))}
        </ul>
        <p className="learn-caveat" data-testid="kresna-models">
          {t('kresna.overlap.models', { model: MEASURED_MODEL, laterModel: KRESNA.modelVersion })}
        </p>
        <Cite source="validation" />
      </section>

      <section className="home-section" aria-labelledby="kresna-retest">
        <div className="learn-prose">
          <h2 id="kresna-retest">{t('kresna.retest.title')}</h2>
          <p>
            {t('kresna.retest.setup', {
              date: longDate(RETEST.date),
              current: RETEST.modelVersion,
              fuelYear: String(RETEST.fuelYear),
            })}
          </p>
          <p data-testid="kresna-retest-result">
            {t('kresna.retest.result', {
              hours: number(RETEST.hours),
              hits: number(RETEST.hits),
              detections: number(RETEST.detections),
              jaccard: number(RETEST.jaccard, 2),
              passJaccard: number(RETEST.passJaccard, 2),
              noSpreadHits: number(RETEST.noSpreadHits),
              noSpreadJaccard: number(RETEST.noSpreadJaccard, 2),
            })}
          </p>
          <p>
            {t('kresna.retest.overpass', {
              hours: number(RETEST.overpassHours),
              percent: number(KRESNA.threshold * 100),
              km: number(RETEST.overpassReachKm, 2),
              hits: number(RETEST.overpassHits),
              detections: number(RETEST.overpassDetections),
            })}
          </p>
        </div>
        <Cite source="validation" />
      </section>

      <section className="home-section" aria-labelledby="kresna-verdict">
        <div className="learn-prose">
          <h2 id="kresna-verdict">{t('kresna.verdict.title')}</h2>
          <p>
            {t('kresna.verdict.text', {
              percent: number(KRESNA.areaUncertaintyPercent),
              fuelYear: String(KRESNA.fuelYear),
            })}
          </p>
          <p>
            <Link to="/method" className="learn-more">
              {t('kresna.verdict.more')}
            </Link>
          </p>
        </div>
      </section>
    </>
  );
}
