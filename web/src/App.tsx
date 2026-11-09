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

export default function App({ api, mock = false }: Props): JSX.Element {
  const { t, i18n } = useTranslation();
  const [landscapes, setLandscapes] = useState<Landscape[]>([]);
  const [landscape, setLandscape] = useState('');
  const [point, setPoint] = useState<Point | null>(null);
  const [speed, setSpeed] = useState('6');
  const [direction, setDirection] = useState('225');
  const [run, setRun] = useState<Pick<Run, 'id' | 'state'> | null>(null);
  const [raster, setRaster] = useState<DecodedRaster | null>(null);
  const [opacity, setOpacity] = useState(0.75);
  const [errorCode, setErrorCode] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const submission = useRef<AbortController | null>(null);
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
    try {
      const value = await api.submit(
        {
          landscape_id: landscape,
          ignition: point,
          wind: { speed_ms: Number(speed), toward_deg: Number(direction) },
          ensemble_size: 500,
          max_steps: 400,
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

  return (
    <div className="app-shell">
      <header>
        <div className="brand">
          <span className="brand-mark" aria-hidden="true" />
          <div>
            <h1>{t('app.title')}</h1>
            <p>{t('app.subtitle')}</p>
          </div>
        </div>
        <span className="mode">{t(mock ? 'app.mock' : 'app.live')}</span>
        <div className="language-switcher">
          <label htmlFor="language">{t('language.label')}</label>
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
      </header>
      <main>
        <aside>
          <h2>{t('controls.title')}</h2>
          <p className="instructions">{t('app.instructions')}</p>
          <form
            onSubmit={(event) => {
              void submit(event);
            }}
          >
            <label htmlFor="landscape">{t('controls.landscape')}</label>
            <select
              id="landscape"
              value={landscape}
              onChange={(event) => chooseLandscape(event.target.value)}
              disabled={busy}
            >
              {landscapes.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.id === 'synthetic-01'
                    ? t('controls.synthetic')
                    : item.id === 'kresna'
                      ? t('controls.kresna')
                      : t('controls.otherLandscape', { name: item.name })}
                </option>
              ))}
            </select>
            <p className="coordinates" aria-live="polite">
              {point
                ? t('controls.coordinates', { lat: number(point.lat), lon: number(point.lon) })
                : t('controls.selectPoint')}
            </p>
            <label htmlFor="speed">{t('controls.speed')}</label>
            <div className="input-row">
              <input
                id="speed"
                type="number"
                min="0"
                max="30"
                step="0.1"
                value={speed}
                onChange={(event) => setSpeed(event.target.value)}
                disabled={busy}
              />
              <output htmlFor="speed">
                {t('controls.speedValue', { value: number(Number(speed)) })}
              </output>
            </div>
            <label htmlFor="direction">{t('controls.direction')}</label>
            <input
              id="direction"
              type="number"
              min="0"
              max="360"
              step="1"
              value={direction}
              onChange={(event) => setDirection(event.target.value)}
              disabled={busy}
            />
            <p className="hint">
              {t('controls.directionValue', { value: number(Number(direction)) })}
            </p>
            <p className="hint">{t('controls.windHelp')}</p>
            {!validWind && <p className="validation">{t('controls.invalidWind')}</p>}
            <button
              className="run-button"
              type="submit"
              disabled={!point || !landscape || !validWind || busy}
            >
              {t(submitting ? 'controls.submitting' : 'controls.run')}
            </button>
          </form>
          <section className="run-status" aria-live="polite" aria-atomic="true">
            {submitting && <p>{t('controls.submitting')}</p>}
            {run && (
              <>
                <h3>{t('status.title')}</h3>
                <p className="run-id">{t('status.runId', { id: run.id })}</p>
                <p className="state">{t(`status.${run.state}`)}</p>
              </>
            )}
          </section>
          {errorCode && (
            <p className="error" role="alert">
              {t(i18n.exists(`errors.${errorCode}`) ? `errors.${errorCode}` : 'errors.generic')}
            </p>
          )}
          {raster && <OverlayControls opacity={opacity} onOpacity={setOpacity} />}
          <p className="notice">{t('app.notice')}</p>
        </aside>
        <section className="map-panel">
          <MapView
            view={view}
            point={point}
            onSelect={select}
            raster={raster}
            opacity={opacity}
            onError={showError}
          />
          {raster && <p className="map-notice">{t('app.notice')}</p>}
        </section>
      </main>
      <footer>
        <p>{t('attribution.elevation')}</p>
        <p>{t('attribution.landCover')}</p>
        <p>{t('attribution.weather')}</p>
      </footer>
    </div>
  );
}
