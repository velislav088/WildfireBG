// SPDX-License-Identifier: GPL-3.0-or-later
// Method and validation (T-067): what has been checked, with the numbers and the file each comes
// from (src/learn/facts.ts). Where the repository has no number, the page gives none.
import { useTranslation } from 'react-i18next';
import i18n from '../i18n';
import en from '../i18n/locales/en/method.json';
import bg from '../i18n/locales/bg/method.json';
import { CALIBRATION_REPORT } from '../map/moment';
import {
  CALIBRATION,
  DEFINITIONS,
  EQUIVALENCE,
  KRESNA,
  MEASURED_MODEL,
  MODEL,
  RETEST,
  SPEED,
  TESTS,
} from './facts';
import { Cite, useLongDate, useNumber } from './format';

i18n.addResourceBundle('en', 'translation', en, true, true);
i18n.addResourceBundle('bg', 'translation', bg, true, true);

export default function Method(): JSX.Element {
  const { t } = useTranslation();
  const number = useNumber();
  const longDate = useLongDate();
  // The year is a name, not a quantity: no thousands separator.
  const year = String(KRESNA.year);
  const ends = {
    perfect: number(DEFINITIONS.overlapPerfect),
    none: number(DEFINITIONS.overlapNone),
  };
  // As the source gives them: CPU times to two decimals, GPU times to three.
  const seconds = (value: number, digits: number): string =>
    t('method.seconds', { value: number(value, digits) });
  const overlaps = [
    { key: 'primary', value: KRESNA.primaryJaccard },
    { key: 'best', value: KRESNA.bestJaccard },
    { key: 'fitted', value: KRESNA.fittedJaccard },
  ] as const;

  return (
    <>
      <section className="learn-intro" aria-labelledby="method-title">
        <h1 id="method-title" className="home-title">
          {t('method.title')}
        </h1>
        <p className="home-lede">
          {t('method.lede', {
            model: MEASURED_MODEL,
            laterModel: KRESNA.modelVersion,
            current: RETEST.modelVersion,
          })}
        </p>
      </section>

      <section className="learn-summary" aria-labelledby="method-summary">
        <h2 id="method-summary">{t('method.summary.title')}</h2>
        <ul>
          {(['same', 'fast', 'kresna', 'tests'] as const).map((key) => (
            <li key={key}>
              {t(`method.summary.${key}`, {
                low: number(SPEED.speedupLow, 1),
                high: number(SPEED.speedupHigh, 1),
                model: MEASURED_MODEL,
                current: RETEST.modelVersion,
              })}
            </li>
          ))}
        </ul>
      </section>

      <section className="home-section" aria-labelledby="method-equal">
        <div className="learn-prose">
          <h2 id="method-equal">{t('method.equal.title')}</h2>
          <p data-testid="method-equal-text">
            {t('method.equal.text', {
              scenarios: number(EQUIVALENCE.scenarios.length),
              seeds: number(EQUIVALENCE.seeds.length),
              runs: number(EQUIVALENCE.runs),
              members: number(EQUIVALENCE.members),
              tolerance: number(EQUIVALENCE.tolerance, 2),
            })}
          </p>
        </div>
        <div className="learn-table-wrap">
          <table className="learn-table">
            <caption>{t('method.equal.caption')}</caption>
            <thead>
              <tr>
                <th scope="col">{t('method.equal.scenario')}</th>
                <th scope="col">{t('method.equal.stresses')}</th>
                <th scope="col" className="is-number">
                  {t('method.equal.difference')}
                </th>
              </tr>
            </thead>
            <tbody>
              {EQUIVALENCE.scenarios.map((scenario) => (
                <tr key={scenario}>
                  <th scope="row">{t(`method.equal.scenarios.${scenario}.name`)}</th>
                  <td>{t(`method.equal.scenarios.${scenario}.text`)}</td>
                  <td className="is-number">{number(EQUIVALENCE.maxDifference)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="learn-prose">
          <p>{t('method.equal.second')}</p>
          <p>
            {t('method.equal.canFail', {
              change: number(EQUIVALENCE.brokenChangePercent),
              low: number(EQUIVALENCE.brokenLow, 2),
              high: number(EQUIVALENCE.brokenHigh, 2),
            })}
          </p>
          <p className="learn-caveat">{t('method.equal.notAccuracy')}</p>
        </div>
        <Cite source="benchmarks" />
      </section>

      <section className="home-section" aria-labelledby="method-speed">
        <div className="learn-prose">
          <h2 id="method-speed">{t('method.speed.title')}</h2>
          <p>
            {t('method.speed.text', {
              cells: number(MODEL.gridCells),
              members: number(MODEL.members),
              steps: number(SPEED.steps),
              runs: number(SPEED.runsForMedian),
            })}
          </p>
        </div>
        <div className="learn-table-wrap">
          <table className="learn-table">
            <caption>{t('method.speed.caption')}</caption>
            <thead>
              <tr>
                <th scope="col">{t('method.speed.landscape')}</th>
                <th scope="col" className="is-number">
                  {t('method.speed.wind')}
                </th>
                <th scope="col" className="is-number">
                  {t('method.speed.cpu')}
                </th>
                <th scope="col" className="is-number">
                  {t('method.speed.gpu')}
                </th>
                <th scope="col" className="is-number">
                  {t('method.speed.speedup')}
                </th>
              </tr>
            </thead>
            <tbody>
              {SPEED.rows.map((row) => (
                <tr key={`${row.landscape}-${row.wind}`}>
                  <th scope="row">{t(`method.speed.landscapes.${row.landscape}`)}</th>
                  <td className="is-number">{t('method.speed.ms', { value: number(row.wind) })}</td>
                  <td className="is-number">{seconds(row.cpu, 2)}</td>
                  <td className="is-number">{seconds(row.gpu, 3)}</td>
                  <td className="is-number">
                    {t('method.speed.times', { value: number(row.speedup, 1) })}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="learn-prose">
          <p>
            {t('method.speed.app', {
              gpu: number(SPEED.appEngineGpu, 2),
              cpu: number(SPEED.appEngineCpu, 2),
              browserGpu: number(SPEED.appBrowserGpu, 1),
              browserCpu: number(SPEED.appBrowserCpu, 1),
            })}
          </p>
          <p className="learn-caveat">{t('method.speed.threads')}</p>
        </div>
        <Cite source="report" />
      </section>

      <section className="home-section" aria-labelledby="method-kresna">
        <div className="learn-prose">
          <h2 id="method-kresna">{t('method.kresna.title', { year })}</h2>
          <p>
            {t('method.kresna.observed', {
              year,
              area: number(KRESNA.observedHa, 1),
              reference: number(KRESNA.referenceHa),
              shift: number(KRESNA.thresholdShiftHa),
            })}
          </p>
          <p>
            {t('method.kresna.runs', {
              runs: number(KRESNA.plannedRuns),
              speed: number(KRESNA.primaryWind),
              toward: number(KRESNA.primaryToward),
              steps: number(KRESNA.primarySteps),
            })}
          </p>
          <p>{t('method.kresna.jaccard', ends)}</p>
        </div>
        <figure className="learn-figure learn-overlap">
          <ul className="learn-bars">
            {overlaps.map(({ key, value }) => (
              <li key={key}>
                <span className="learn-bar-name">{t(`method.kresna.overlap.${key}`)}</span>
                <span className="learn-bar-track" aria-hidden="true">
                  <span
                    className={`learn-bar-fill ${key === 'fitted' ? 'is-cpu' : 'is-gpu'}`}
                    style={{ width: `${Math.max(value * 100, 0.6)}%` }}
                  />
                </span>
                <span className="learn-bar-value">{number(value, 2)}</span>
              </li>
            ))}
          </ul>
          <figcaption>
            {t('method.kresna.caption', { ...ends, threshold: number(KRESNA.threshold, 1) })}
          </figcaption>
        </figure>
        <div className="learn-prose">
          <p data-testid="method-kresna-result">
            {t('method.kresna.result', {
              primary: number(KRESNA.primaryJaccard, 2),
              best: number(KRESNA.bestJaccard, 2),
              bestToward: number(KRESNA.bestToward),
              low: number(KRESNA.predictedLowHa),
              high: number(KRESNA.predictedHighHa),
              observed: number(KRESNA.observedShortHa),
              km: number(KRESNA.ignitionOffsetKm),
            })}
          </p>
          <p>
            {t('method.kresna.fitted', {
              runs: number(KRESNA.fittedRuns),
              gpu: number(KRESNA.fittedGpuSeconds),
              cpu: number(KRESNA.fittedCpuSeconds),
              jaccard: number(KRESNA.fittedJaccard, 2),
            })}
          </p>
          <p data-testid="method-kresna-retest">
            {t('method.kresna.retest', {
              current: RETEST.modelVersion,
              date: longDate(RETEST.date),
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
            {t('method.kresna.retestInputs', {
              below: number(RETEST.windHoursBelow),
              total: number(RETEST.windHours),
              windMin: number(CALIBRATION.windMin),
              fuelYear: String(RETEST.fuelYear),
            })}
          </p>
          <p className="learn-caveat">
            {t('method.kresna.verdict', {
              percent: number(KRESNA.areaUncertaintyPercent),
              fuelYear: String(KRESNA.fuelYear),
            })}
          </p>
        </div>
        <Cite source="validation" />
      </section>

      <section className="home-section" aria-labelledby="method-time">
        <div className="learn-prose">
          <h2 id="method-time">{t('method.time.title')}</h2>
          <p data-testid="method-time-text">
            {t('method.time.text', {
              windMin: number(CALIBRATION.windMin),
              windMax: number(CALIBRATION.windMax),
              height: number(CALIBRATION.windHeight),
              slope: number(CALIBRATION.slopeMax),
            })}
          </p>
          <p>{t('method.time.downhill')}</p>
          <p>{t('method.time.fast', { cutoff: number(CALIBRATION.cutoff) })}</p>
          <p data-testid="method-time-outside">
            {t('method.time.outside', {
              slope: number(CALIBRATION.slopeMax),
              cutoff: number(CALIBRATION.cutoff),
              kresna: number(CALIBRATION.steepKresnaPercent),
              synthetic: number(CALIBRATION.steepSyntheticPercent),
            })}
          </p>
          <p>
            <a className="learn-more" href={CALIBRATION_REPORT} rel="noreferrer">
              {t('method.time.report')}
            </a>
          </p>
          <Cite source={['realTime', 'calibration']} />
        </div>
      </section>

      <section className="home-section" aria-labelledby="method-tests">
        <div className="learn-prose">
          <h2 id="method-tests">{t('method.tests.title')}</h2>
          <p>{t('method.tests.text')}</p>
        </div>
        <div className="learn-table-wrap">
          <table className="learn-table">
            <caption>
              {t('method.tests.caption', {
                date: longDate(TESTS.date),
              })}
            </caption>
            <thead>
              <tr>
                <th scope="col">{t('method.tests.kind')}</th>
                <th scope="col" className="is-number">
                  {t('method.tests.count')}
                </th>
              </tr>
            </thead>
            <tbody>
              {TESTS.rows.map(({ id, count }) => (
                <tr key={id}>
                  <th scope="row">
                    {t(`method.tests.kinds.${id}`, {
                      cpu: number(TESTS.engineCpu),
                      gpu: number(TESTS.engineGpu),
                      equal: number(TESTS.engineEquivalence),
                      axe: number(TESTS.axe),
                    })}
                  </th>
                  <td className="is-number">{number(count)}</td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr>
                <th scope="row">{t('method.tests.total')}</th>
                <td className="is-number">{number(TESTS.total)}</td>
              </tr>
            </tfoot>
          </table>
        </div>
        <Cite source="testing" />
      </section>

      <section className="home-section" aria-labelledby="method-limits">
        <div className="learn-prose">
          <h2 id="method-limits">{t('method.limits.title')}</h2>
          <ul className="learn-list">
            {(
              [
                'calibrated',
                'notValidated',
                'weather',
                'time',
                'physics',
                'fuel',
                'threshold',
              ] as const
            ).map((key) => (
              <li key={key}>{t(`method.limits.${key}`, { year })}</li>
            ))}
          </ul>
          <Cite source="spreadModel" />
        </div>
      </section>
    </>
  );
}
