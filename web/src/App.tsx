// SPDX-License-Identifier: GPL-3.0-or-later
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ApiError } from './api/client';
import { isTerminal, pollRun } from './api/poll';
import type { Api, Landscape, Point, Run } from './api/types';
import MapView from './map/MapView';
import OverlayControls from './map/OverlayControls';
import { gridBounds, type Bounds } from './map/bounds';
import { decodeProbability, type DecodedRaster } from './map/decoder';

interface Props {
  api: Api;
  mock?: boolean;
}

// Fixed by the app: every run simulates this many fires for 400 steps (docs/api.md limits).
const ENSEMBLE_SIZE = 500;
const MAX_STEPS = 400;

interface Submitted {
  landscape: string;
  speed: number;
  direction: number;
}

export default function App({ api, mock = false }: Props): JSX.Element {
  const { t, i18n } = useTranslation();
  const [landscapes, setLandscapes] = useState<Landscape[]>([]);
  const [landscape, setLandscape] = useState('');
  const [point, setPoint] = useState<Point | null>(null);
  const [speed, setSpeed] = useState('6');
  const [direction, setDirection] = useState('225');
  const [run, setRun] = useState<Pick<Run, 'id' | 'state'> | null>(null);
  const [submitted, setSubmitted] = useState<Submitted | null>(null);
  const [raster, setRaster] = useState<DecodedRaster | null>(null);
  const [opacity, setOpacity] = useState(0.75);
  const [errorCode, setErrorCode] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const submission = useRef<AbortController | null>(null);
  const result = useRef<HTMLElement>(null);
  const select = useCallback((value: Point) => setPoint(value), []);
  const showError = useCallback((error: unknown): void => {
    setErrorCode(error instanceof ApiError ? error.code : 'generic');
  }, []);
  useEffect(() => {
    document.title = t('app.title');
    document.documentElement.lang = i18n.resolvedLanguage ?? 'en';
  }, [i18n.resolvedLanguage, t]);
  useEffect(() => {
    const controller = new AbortController();
    void api
      .landscapes(controller.signal)
      .then((items) => {
        if (!controller.signal.aborted) {
          setLandscapes(items);
          setLandscape(items[0]?.id ?? '');
        }
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted) showError(error);
      });
    return () => {
      controller.abort();
      submission.current?.abort();
    };
  }, [api, showError]);
  // The map recentres on the selected tile, computed from its north-west origin the
  // same way as the overlay (ADR-0014).
  const view = useMemo<Bounds | null>(() => {
    const item = landscapes.find((value) => value.id === landscape);
    if (!item?.origin) return null;
    try {
      return gridBounds(item);
    } catch {
      return null;
    }
  }, [landscapes, landscape]);
  function chooseLandscape(id: string): void {
    // An ignition or result from another tile does not apply to the new one.
    setLandscape(id);
    setPoint(null);
    setRaster(null);
    setRun(null);
    setSubmitted(null);
    setErrorCode(null);
  }
  const runId = run?.id;
  useEffect(() => {
    if (!runId) return;
    const controller = new AbortController();
    void pollRun(
      api,
      runId,
      (value) => {
        setRun(value);
        if (value.state === 'succeeded') {
          void api
            .result(runId, controller.signal)
            .then(async (value) => {
              const bytes = await api.probability(value, controller.signal);
              const decoded = await decodeProbability(bytes, value.grid, controller.signal);
              if (!controller.signal.aborted) setRaster(decoded);
            })
            .catch((error: unknown) => {
              if (!controller.signal.aborted) showError(error);
            });
        } else if (value.state === 'failed' || value.state === 'expired') {
          setErrorCode(value.error?.code ?? 'generic');
        }
      },
      controller.signal,
    ).catch((error: unknown) => {
      if (!controller.signal.aborted) {
        showError(error);
        setRun(null);
      }
    });
    return () => controller.abort();
  }, [api, runId, showError]);
  // On a wide screen the sheet scrolls on its own, so bring a new result into its view.
  // Focus stays where it is, and on a phone the page is not scrolled away from the map.
  useEffect(() => {
    if (!raster || !window.matchMedia?.('(min-width: 761px)').matches) return;
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    result.current?.scrollIntoView?.({ block: 'nearest', behavior: reduce ? 'auto' : 'smooth' });
  }, [raster]);
  useEffect(() => {
    if (!errorCode || !window.matchMedia?.('(min-width: 761px)').matches) return;
    document.querySelector('.sheet .error')?.scrollIntoView?.({ block: 'nearest' });
  }, [errorCode]);
  const validWind =
    speed.trim() !== '' &&
    direction.trim() !== '' &&
    Number.isFinite(Number(speed)) &&
    Number(speed) >= 0 &&
    Number(speed) <= 30 &&
    Number.isFinite(Number(direction)) &&
    Number(direction) >= 0 &&
    Number(direction) <= 360;
  const busy = submitting || (run !== null && !isTerminal(run.state));
  const number = (value: number): string =>
    new Intl.NumberFormat(i18n.resolvedLanguage, { maximumFractionDigits: 5 }).format(value);
  const landscapeName = (id: string): string => {
    const item = landscapes.find((value) => value.id === id);
    if (id === 'synthetic-01') return t('controls.synthetic');
    if (id === 'kresna') return t('controls.kresna');
    return t('controls.otherLandscape', { name: item?.name ?? id });
  };

  async function submit(event: React.FormEvent): Promise<void> {
    event.preventDefault();
    if (!point || !landscape || !validWind || busy) return;
    submission.current?.abort();
    const controller = new AbortController();
    submission.current = controller;
    setSubmitting(true);
    setRaster(null);
    setErrorCode(null);
    setRun(null);
    setSubmitted({ landscape, speed: Number(speed), direction: Number(direction) });
    try {
      const value = await api.submit(
        {
          landscape_id: landscape,
          ignition: point,
          wind: { speed_ms: Number(speed), toward_deg: Number(direction) },
          ensemble_size: ENSEMBLE_SIZE,
          max_steps: MAX_STEPS,
        },
        controller.signal,
      );
      if (!controller.signal.aborted) setRun(value);
    } catch (error) {
      if (!controller.signal.aborted) showError(error);
    } finally {
      if (!controller.signal.aborted) setSubmitting(false);
    }
  }

  const steps = [Boolean(landscape), point !== null, validWind];
  const stepClass = (index: number): string =>
    `step${steps[index] ? ' is-done' : ''}${steps.slice(0, index).every(Boolean) && !steps[index] ? ' is-current' : ''}`;

  return (
    <div className="app-shell">
      <header className="masthead">
        <div className="brand">
          <svg className="brand-mark" viewBox="0 0 40 40" aria-hidden="true" focusable="false">
            <ellipse cx="20" cy="21" rx="17" ry="13" />
            <ellipse cx="19" cy="21" rx="11.5" ry="8.5" />
            <ellipse cx="18" cy="21" rx="6" ry="4.5" />
            <circle className="brand-ember" cx="17" cy="21" r="2.6" />
          </svg>
          <div>
            <h1 className="wordmark">{t('app.title')}</h1>
            <p className="tagline">{t('app.subtitle')}</p>
          </div>
        </div>
        <div className="masthead-tools">
          <div className="language-switcher">
            <label htmlFor="language" className="visually-hidden">
              {t('language.label')}
            </label>
            <select
              id="language"
              value={i18n.resolvedLanguage}
              onChange={(event) => {
                void i18n.changeLanguage(event.target.value);
              }}
            >
              <option value="en" lang="en">
                {t('language.en')}
              </option>
              <option value="bg" lang="bg">
                {t('language.bg')}
              </option>
            </select>
          </div>
        </div>
      </header>
      <aside className="sheet" aria-labelledby="sheet-title">
        <span className="sheet-grabber" aria-hidden="true" />
        <div className="sheet-head">
          <h2 id="sheet-title" className="sheet-title">
            {t('controls.title')}
          </h2>
          <span className={`mode${mock ? ' is-mock' : ''}`}>
            {t(mock ? 'app.mock' : 'app.live')}
          </span>
        </div>
        <p className="instructions">{t('app.instructions')}</p>
        <form
          className="steps"
          onSubmit={(event) => {
            void submit(event);
          }}
        >
          <ol className="step-list" aria-label={t('controls.stepsLabel')}>
            <li className={stepClass(0)}>
              <span className="step-marker" aria-hidden="true">
                {number(1)}
              </span>
              <div className="step-body">
                <label htmlFor="landscape" className="step-title">
                  {t('controls.landscape')}
                </label>
                <select
                  id="landscape"
                  value={landscape}
                  onChange={(event) => chooseLandscape(event.target.value)}
                  disabled={busy}
                >
                  {landscapes.map((item) => (
                    <option key={item.id} value={item.id}>
                      {landscapeName(item.id)}
                    </option>
                  ))}
                </select>
              </div>
            </li>
            <li className={stepClass(1)}>
              <span className="step-marker" aria-hidden="true">
                {number(2)}
              </span>
              <div className="step-body">
                <h3 className="step-title">{t('controls.ignition')}</h3>
                <p className={`coordinates${point ? ' has-point' : ''}`} aria-live="polite">
                  {point
                    ? t('controls.coordinates', { lat: number(point.lat), lon: number(point.lon) })
                    : t('controls.selectPoint')}
                </p>
              </div>
            </li>
            <li className={stepClass(2)}>
              <span className="step-marker" aria-hidden="true">
                {number(3)}
              </span>
              <div className="step-body">
                <h3 className="step-title">{t('controls.wind')}</h3>
                <div className="wind-fields">
                  <div className="field">
                    <label htmlFor="speed">{t('controls.speed')}</label>
                    <input
                      id="speed"
                      type="number"
                      inputMode="decimal"
                      min="0"
                      max="30"
                      step="0.1"
                      value={speed}
                      onChange={(event) => setSpeed(event.target.value)}
                      disabled={busy}
                    />
                    <output htmlFor="speed" className="field-note">
                      {t('controls.speedValue', { value: number(Number(speed)) })}
                    </output>
                  </div>
                  <div className="field">
                    <label htmlFor="direction">{t('controls.direction')}</label>
                    <input
                      id="direction"
                      type="number"
                      inputMode="numeric"
                      min="0"
                      max="360"
                      step="1"
                      value={direction}
                      onChange={(event) => setDirection(event.target.value)}
                      disabled={busy}
                    />
                    <p className="field-note">
                      {t('controls.directionValue', { value: number(Number(direction)) })}
                    </p>
                  </div>
                </div>
                <p className="hint">{t('controls.windHelp')}</p>
                {!validWind && <p className="validation">{t('controls.invalidWind')}</p>}
              </div>
            </li>
          </ol>
          <button
            className="run-button"
            type="submit"
            disabled={!point || !landscape || !validWind || busy}
          >
            {t(submitting ? 'controls.submitting' : 'controls.run')}
          </button>
        </form>
        <section className="run-status" aria-live="polite" aria-atomic="true">
          {submitting && <p className="state">{t('controls.submitting')}</p>}
          {run && (
            <>
              <h3>{t('status.title')}</h3>
              <p className={`state is-${run.state}`}>{t(`status.${run.state}`)}</p>
              {!isTerminal(run.state) && (
                <div className="progress" role="progressbar" aria-label={t('status.progress')}>
                  <span />
                </div>
              )}
              <p className="run-id">{t('status.runId', { id: run.id })}</p>
            </>
          )}
        </section>
        {errorCode && (
          <p className="error" role="alert">
            {t(i18n.exists(`errors.${errorCode}`) ? `errors.${errorCode}` : 'errors.generic')}
          </p>
        )}
        {raster && (
          <section className="result" ref={result}>
            {submitted && (
              <>
                <h3>{t('summary.title')}</h3>
                <dl className="summary">
                  <div>
                    <dt>{t('summary.landscape')}</dt>
                    <dd>{landscapeName(submitted.landscape)}</dd>
                  </div>
                  <div>
                    <dt>{t('summary.wind')}</dt>
                    <dd>
                      {t('summary.windValue', {
                        speed: number(submitted.speed),
                        direction: number(submitted.direction),
                      })}
                    </dd>
                  </div>
                  <div>
                    <dt>{t('summary.members')}</dt>
                    <dd>{number(ENSEMBLE_SIZE)}</dd>
                  </div>
                </dl>
              </>
            )}
            <OverlayControls opacity={opacity} onOpacity={setOpacity} />
          </section>
        )}
        <p className="notice">{t('app.notice')}</p>
      </aside>
      <main className="map-panel">
        <MapView
          view={view}
          point={point}
          onSelect={select}
          raster={raster}
          opacity={opacity}
          onError={showError}
        />
        {raster && <p className="map-notice">{t('app.notice')}</p>}
      </main>
      <footer className="attribution">
        <p>{t('attribution.elevation')}</p>
        <p>{t('attribution.landCover')}</p>
        <p>{t('attribution.weather')}</p>
      </footer>
    </div>
  );
}
