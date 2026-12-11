// SPDX-License-Identifier: GPL-3.0-or-later
import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ApiError } from './api/client';
import { readLandscapes, writeLandscapes } from './api/landscapeCache';
import { isTerminal, pollRun } from './api/poll';
import type { Api, Landscape, Point } from './api/types';
import MapView from './map/MapView';
import OverlayControls from './map/OverlayControls';
import { gridBounds, insideBounds, type Bounds } from './map/bounds';
import { canUse3d, RELIEF_LANDSCAPES } from './three/cells';
import type { DecodedRaster } from './map/decoder';
import {
  DEFAULT_HORIZON_MIN,
  LONG_RUN_STEPS,
  MAX_HORIZON_MIN,
  parseDuration,
  stepsFor,
} from './map/duration';
import CommandMenu, { type Command } from './ui/CommandMenu';
import { Link, navigate } from './router';
import LanguageSelect from './ui/LanguageSelect';
import ThemeButton from './ui/ThemeButton';
import {
  entryFromRun,
  useRunHistory,
  type HistoryEntry,
  type RunView,
} from './history/sessionRuns';
import UndoToast, { type UndoState } from './ui/UndoToast';
import { prefersReducedMotion, withViewTransition } from './ui/motion';
import { ariaShortcut, isMod, Keys, shortcutKeys } from './ui/shortcuts';
import { useBackToClose } from './ui/useBackToClose';

interface Props {
  api: Api;
  mock?: boolean;
}

// Every run simulates this many fires (docs/api.md limits).
const ENSEMBLE_SIZE = 500;
const PHONE = '(max-width: 760px)';
// A downward swipe longer than this on the sheet's handle hides the sheet.
const SWIPE_PX = 72;

interface Submitted {
  landscape: string;
  speed: number;
  direction: number;
}

/** Everything a result consists of, kept so that clearing or replacing it can be undone. */
interface Snapshot {
  landscape: string;
  point: Point | null;
  run: RunView | null;
  submitted: Submitted | null;
  raster: DecodedRaster | null;
}

// The GeoTIFF decoder is only needed for a result, so it stays out of the first screen.
const loadDecoder = () => import('./map/decoder');
// So is the time control: it is drawn only for a result that has an arrival-time raster.
const TimeControl = lazy(() => import('./map/TimeControl'));
// What the times of a result rest on (ADR-0029): with the first result, as is the time scale code.
const loadMoment = () => import('./map/moment');
const ResultTime = lazy(() => import('./map/ResultTime'));
// The wind compass and the current-wind button are loaded on demand too (T-035).
const WindControls = lazy(() => import('./map/WindControls'));
// The result line and the list of recent runs load with the first result (T-037).
const RunLine = lazy(() => import('./history/RunHistory').then((m) => ({ default: m.RunLine })));
const RunList = lazy(() => import('./history/RunHistory').then((m) => ({ default: m.RunList })));
// The relief of a landscape with baked terrain (T-088): its own chunk, and three.js after it.
const relief = () => import('./three/MapRelief');
const MapRelief = lazy(relief);
const ReliefSwitch = lazy(() => relief().then((m) => ({ default: m.ReliefSwitch })));
const ReliefIgnition = lazy(() => relief().then((m) => ({ default: m.ReliefIgnition })));

function useMedia(query: string): boolean {
  const [matches, setMatches] = useState(() => window.matchMedia?.(query).matches ?? false);
  useEffect(() => {
    const list = window.matchMedia?.(query);
    if (!list) return;
    const update = (): void => setMatches(list.matches);
    update();
    list.addEventListener?.('change', update);
    return () => list.removeEventListener?.('change', update);
  }, [query]);
  return matches;
}

export default function App({ api, mock = false }: Props): JSX.Element {
  const { t, i18n } = useTranslation();
  const cacheScope = mock ? 'demo' : 'live';
  const [cached] = useState(() => readLandscapes(cacheScope));
  const [landscapes, setLandscapes] = useState<Landscape[]>(() => cached ?? []);
  const [landscape, setLandscape] = useState(() => cached?.[0]?.id ?? '');
  const [point, setPoint] = useState<Point | null>(null);
  // Without WebGL the relief is never mounted: the flat map is the view from the first paint.
  const [reliefOn, setReliefOn] = useState(canUse3d);
  const [speed, setSpeed] = useState('6');
  const [direction, setDirection] = useState('225');
  // The simulated time, in hours and minutes, sent as `horizon_min` (ADR-0029, item 10).
  const [hours, setHours] = useState(String(Math.floor(DEFAULT_HORIZON_MIN / 60)));
  const [minutes, setMinutes] = useState(String(DEFAULT_HORIZON_MIN % 60));
  const [run, setRun] = useState<RunView | null>(null);
  const [submitted, setSubmitted] = useState<Submitted | null>(null);
  const [raster, setRaster] = useState<DecodedRaster | null>(null);
  const [opacity, setOpacity] = useState(0.75);
  const [errorCode, setErrorCode] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [reopened, setReopened] = useState(false);
  const [undo, setUndo] = useState<(UndoState & { snapshot: Snapshot }) | null>(null);
  const phone = useMedia(PHONE);
  const { entries, record } = useRunHistory(cacheScope, !mock);
  // performance.now() at the moment of submitting; null for a run shown again from the list.
  const [reload, setReload] = useState(0);
  const wallStart = useRef<number | null>(null);
  const submission = useRef<AbortController | null>(null);
  const restoredRun = useRef<string | null>(null);
  const result = useRef<HTMLElement>(null);
  const form = useRef<HTMLFormElement>(null);
  const sheet = useRef<HTMLElement>(null);
  const sheetBody = useRef<HTMLDivElement>(null);
  const drag = useRef<{ y: number; dy: number } | null>(null);
  // Read through a ref so that `select` keeps one identity: MapView rebuilds the map when it changes.
  const viewRef = useRef<Bounds | null>(null);
  const select = useCallback((value: Point) => {
    if (viewRef.current && !insideBounds(viewRef.current, value)) {
      // Outside the tile: say so now and send nothing (the API would answer the same).
      setErrorCode('ignition_outside_landscape');
      return;
    }
    setErrorCode((code) => (code === 'ignition_outside_landscape' ? null : code));
    setPoint(value);
    // Warm the decoder while the user sets the wind, so the result appears without a wait.
    void loadDecoder();
  }, []);
  const showError = useCallback((error: unknown): void => {
    setErrorCode(error instanceof ApiError ? error.code : 'generic');
  }, []);
  useEffect(() => {
    document.title = `${t('app.title')}: ${t('app.map')}`;
    return () => {
      document.title = t('app.title');
    };
  }, [i18n.resolvedLanguage, t]);
  useEffect(() => {
    const controller = new AbortController();
    void api
      .landscapes(controller.signal)
      .then((items) => {
        if (controller.signal.aborted) return;
        writeLandscapes(cacheScope, items);
        setLandscapes(items);
        // Keep a choice made from the cached list if the fresh list still has it.
        setLandscape((current) =>
          items.some((item) => item.id === current) ? current : (items[0]?.id ?? ''),
        );
      })
      .catch((error: unknown) => {
        // A cached list is still usable; only a first visit without one shows the error.
        if (!controller.signal.aborted && !cached) showError(error);
      });
    return () => {
      controller.abort();
      submission.current?.abort();
    };
  }, [api, showError, cacheScope, cached]);
  // The map recentres on the selected tile and draws its rectangle. The extent is the API's
  // `bounds` (ADR-0016), or the same computation as the overlay when it is missing (ADR-0014).
  const view = useMemo<Bounds | null>(() => {
    const item = landscapes.find((value) => value.id === landscape);
    if (!item?.origin) return null;
    try {
      return gridBounds(item);
    } catch {
      return null;
    }
  }, [landscapes, landscape]);

  viewRef.current = view;
  const item = landscapes.find((value) => value.id === landscape);
  const hasRelief = view !== null && item !== undefined && RELIEF_LANDSCAPES.includes(landscape);
  const windToward =
    direction.trim() !== '' && Number(direction) >= 0 && Number(direction) <= 360
      ? Number(direction)
      : null;

  const snapshot = (): Snapshot => ({ landscape, point, run, submitted, raster });
  function offerUndo(message: string): void {
    setUndo({ id: Date.now(), message, snapshot: snapshot() });
  }
  function restore(): void {
    if (!undo) return;
    const saved = undo.snapshot;
    submission.current?.abort();
    // The restored run already has its result; do not poll and decode it again.
    restoredRun.current = saved.run?.id ?? null;
    withViewTransition(() => {
      setSubmitting(false);
      setLandscape(saved.landscape);
      setPoint(saved.point);
      setRun(saved.run);
      setSubmitted(saved.submitted);
      setRaster(saved.raster);
      setErrorCode(null);
      setUndo(null);
    });
  }
  function chooseLandscape(id: string): void {
    if (id === landscape) return;
    if (raster) offerUndo(t('undo.landscapeCleared'));
    // An ignition or result from another tile does not apply to the new one.
    withViewTransition(() => {
      setLandscape(id);
      setPoint(null);
      setRaster(null);
      setRun(null);
      setSubmitted(null);
      setErrorCode(null);
    });
  }
  function clearResult(): void {
    if (!raster) return;
    offerUndo(t('undo.cleared'));
    withViewTransition(() => {
      setRaster(null);
      setRun(null);
      setSubmitted(null);
      setErrorCode(null);
    });
  }

  // Every finished run with its result on screen goes into the session list (once per run).
  useEffect(() => {
    if (!raster || !run) return;
    const entry = entryFromRun(
      run,
      wallStart.current === null ? null : Math.round(performance.now() - wallStart.current),
    );
    if (!entry) return;
    wallStart.current = null;
    record(entry);
  }, [raster, run, record]);
  // Shows a run of the list again: the same polling and result path as a new run, without a
  // submission. A result on screen is replaced, so Undo brings it back.
  function openRun(entry: HistoryEntry): void {
    // A run whose result is not on screen (not loaded, or it failed) can always be asked for again.
    if (busy || (raster && entry.id === run?.id)) return;
    if (raster) offerUndo(t('undo.replaced'));
    submission.current?.abort();
    wallStart.current = null;
    withViewTransition(() => {
      // The request starts only with this change, after the old result is cleared.
      setReload((count) => count + 1);
      setLandscape(entry.landscape);
      setPoint(entry.point);
      setSpeed(String(entry.speed));
      setDirection(String(entry.direction));
      if (entry.minutes !== null) {
        setHours(String(Math.floor(entry.minutes / 60)));
        setMinutes(String(entry.minutes % 60));
      }
      setRaster(null);
      setErrorCode(null);
      setSubmitted({
        landscape: entry.landscape,
        speed: entry.speed,
        direction: entry.direction,
      });
      setRun({ id: entry.id, state: 'succeeded' });
    });
  }

  const runId = run?.id;
  useEffect(() => {
    if (!runId) return;
    if (restoredRun.current === runId) {
      restoredRun.current = null;
      return;
    }
    const controller = new AbortController();
    void pollRun(
      api,
      runId,
      (value) => {
        setRun(value);
        if (value.state === 'succeeded') {
          void api
            .result(runId, controller.signal)
            .then(async (found) => {
              // The run's own time scale (ADR-0029, item 12); none if its fields are missing.
              const { timeScale, runSteps, outsideDomain } = await loadMoment();
              const scale = timeScale(found) ?? timeScale(value);
              const outside = outsideDomain(found) || outsideDomain(value);
              const maxSteps = runSteps(value.request, scale);
              const bytes = await api.probability(found, controller.signal);
              const { decodeProbability, decodeArrival, makeFrames } = await loadDecoder();
              const decoded = await decodeProbability(bytes, found.grid, controller.signal);
              decoded.time = scale;
              decoded.outside = outside;
              decoded.steps = maxSteps;
              // An older engine has no arrival-time raster (ADR-0024). If it is missing or cannot
              // be read, the result is still the static map, as before. So is a run whose length
              // in steps cannot be known.
              if (found.arrival_time_url && maxSteps !== null) {
                try {
                  const arrival = await decodeArrival(
                    await api.arrival(found, controller.signal),
                    found.grid,
                    controller.signal,
                  );
                  decoded.frames = makeFrames(decoded, arrival, maxSteps, found.grid.cell_size_m);
                } catch (error) {
                  if (controller.signal.aborted) throw error;
                }
              }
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
  }, [api, runId, reload, showError]);
  // On a wide screen the sheet scrolls on its own, so bring a new result into its view.
  // Focus stays where it is, and on a phone the page is not scrolled away from the map.
  useEffect(() => {
    if (!raster || !window.matchMedia?.('(min-width: 761px)').matches) return;
    const reduce = prefersReducedMotion();
    result.current?.scrollIntoView?.({ block: 'nearest', behavior: reduce ? 'auto' : 'smooth' });
  }, [raster]);
  useEffect(() => {
    if (!errorCode || !window.matchMedia?.('(min-width: 761px)').matches) return;
    document.querySelector('.sheet .error')?.scrollIntoView?.({ block: 'nearest' });
  }, [errorCode]);

  // Phone sheet: hidden content is inert, so Tab skips what cannot be seen.
  const sheetHidden = phone && collapsed;
  useEffect(() => {
    if (sheetBody.current) sheetBody.current.inert = sheetHidden;
  }, [sheetHidden]);
  useEffect(() => {
    if (!phone) setCollapsed(false);
  }, [phone]);
  const closeMenu = useCallback(() => setMenuOpen(false), []);
  const hideSheet = useCallback(() => {
    setCollapsed(true);
    setReopened(false);
  }, []);
  function showSheet(): void {
    setCollapsed(false);
    setReopened(true);
  }
  useBackToClose(menuOpen, closeMenu);
  // A sheet the user brought back is closed again by the browser's back gesture.
  useBackToClose(phone && !collapsed && reopened, hideSheet);

  const validWind =
    speed.trim() !== '' &&
    direction.trim() !== '' &&
    Number.isFinite(Number(speed)) &&
    Number(speed) >= 0 &&
    Number(speed) <= 30 &&
    Number.isFinite(Number(direction)) &&
    Number(direction) >= 0 &&
    Number(direction) <= 360;
  const horizon = parseDuration(hours, minutes);
  // Steps are shown only where the form needs them, from the landscape's own step length.
  const landscapeStep = item?.time_step_s;
  const horizonSteps =
    horizon !== null &&
    typeof landscapeStep === 'number' &&
    Number.isFinite(landscapeStep) &&
    landscapeStep > 0
      ? stepsFor(horizon, landscapeStep)
      : null;
  const busy = submitting || (run !== null && !isTerminal(run.state));
  const canRun = Boolean(point && landscape && validWind && horizon !== null && !busy);
  const pending = busy || (run?.state === 'succeeded' && !raster && !errorCode);
  const number = (value: number): string =>
    new Intl.NumberFormat(i18n.resolvedLanguage, { maximumFractionDigits: 5 }).format(value);
  const landscapeName = (id: string): string => {
    const item = landscapes.find((value) => value.id === id);
    if (id === 'synthetic-01') return t('controls.synthetic');
    if (id === 'kresna') return t('controls.kresna');
    return t('controls.otherLandscape', { name: item?.name ?? id });
  };

  async function submit(event?: React.FormEvent): Promise<void> {
    event?.preventDefault();
    if (!point || !landscape || !validWind || horizon === null || busy) return;
    if (raster) offerUndo(t('undo.replaced'));
    submission.current?.abort();
    const controller = new AbortController();
    submission.current = controller;
    setSubmitting(true);
    wallStart.current = performance.now();
    setRaster(null);
    setErrorCode(null);
    setRun(null);
    setSubmitted({
      landscape,
      speed: Number(speed),
      direction: Number(direction),
    });
    try {
      const value = await api.submit(
        {
          landscape_id: landscape,
          ignition: point,
          wind: { speed_ms: Number(speed), toward_deg: Number(direction) },
          ensemble_size: ENSEMBLE_SIZE,
          horizon_min: horizon,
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

  function focusField(id: string): void {
    if (sheetHidden) setCollapsed(false);
    window.setTimeout(() => {
      const field = document.getElementById(id) as HTMLInputElement | null;
      field?.focus();
      field?.select?.();
    }, 0);
  }

  // Global shortcuts: Mod+K opens the command menu, Mod+Enter runs, Mod+Z undoes.
  const keys = useRef({ canRun, undo: Boolean(undo), restore });
  keys.current = { canRun, undo: Boolean(undo), restore };
  useEffect(() => {
    function onKey(event: KeyboardEvent): void {
      if (!isMod(event) || event.altKey || event.shiftKey) return;
      const key = event.key.toLowerCase();
      if (key === 'k') {
        event.preventDefault();
        setMenuOpen((open) => !open);
      } else if (key === 'enter' && keys.current.canRun) {
        event.preventDefault();
        form.current?.requestSubmit();
      } else if (key === 'z' && keys.current.undo) {
        // Leave text undo inside fields alone.
        const target = event.target as HTMLElement | null;
        if (target?.matches?.('input:not([type=range]), textarea')) return;
        event.preventDefault();
        keys.current.restore();
      }
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const commands: Command[] = [
    ...landscapes.map((item) => ({
      id: `landscape-${item.id}`,
      group: t('commands.landscape'),
      label: landscapeName(item.id),
      disabled: busy || item.id === landscape,
      run: () => chooseLandscape(item.id),
    })),
    {
      id: 'wind-speed',
      group: t('commands.wind'),
      label: t('commands.windSpeed'),
      disabled: busy,
      run: () => focusField('speed'),
    },
    {
      id: 'wind-direction',
      group: t('commands.wind'),
      label: t('commands.windDirection'),
      disabled: busy,
      run: () => focusField('direction'),
    },
    {
      id: 'duration',
      group: t('commands.run'),
      label: t('commands.duration'),
      disabled: busy,
      run: () => focusField('hours'),
    },
    {
      id: 'run',
      group: t('commands.run'),
      label: t('controls.run'),
      keys: shortcutKeys('Enter'),
      disabled: !canRun,
      run: () => form.current?.requestSubmit(),
    },
    {
      id: 'clear',
      group: t('commands.run'),
      label: t('controls.clear'),
      disabled: !raster,
      run: clearResult,
    },
    ...(
      [
        ['home', '/'],
        ['cluster', '/cluster'],
        ['guide', '/guide'],
        ['how', '/how-it-works'],
        ['method', '/method'],
      ] as const
    ).map(([id, to]) => ({
      id,
      group: t('commands.go'),
      label: t(`commands.${id}`),
      run: () => navigate(to),
    })),
    ...(['en', 'bg'] as const).map((language) => ({
      id: `language-${language}`,
      group: t('commands.language'),
      label: t(`language.${language}`),
      disabled: i18n.resolvedLanguage === language,
      run: () => void i18n.changeLanguage(language),
    })),
  ];

  const steps = [Boolean(landscape), point !== null, validWind && horizon !== null];
  const stepClass = (index: number): string =>
    `step${steps[index] ? ' is-done' : ''}${steps.slice(0, index).every(Boolean) && !steps[index] ? ' is-current' : ''}`;

  // Swipe on the sheet's handle: the sheet follows the finger, then hides or springs back.
  // The release is a CSS transition from wherever the sheet is, so it can be reversed mid-way.
  const swipe = {
    onPointerDown: (event: React.PointerEvent) => {
      if (!phone || event.button !== 0) return;
      drag.current = { y: event.clientY, dy: 0 };
      (event.currentTarget as HTMLElement).setPointerCapture?.(event.pointerId);
      sheet.current?.classList.add('is-dragging');
    },
    onPointerMove: (event: React.PointerEvent) => {
      if (!drag.current) return;
      const dy = event.clientY - drag.current.y;
      drag.current.dy = dy;
      const offset = collapsed ? Math.min(0, Math.max(dy, -160)) : Math.max(0, dy);
      sheet.current?.style.setProperty('--drag', `${offset}px`);
    },
    onPointerUp: () => {
      const moved = drag.current?.dy ?? 0;
      drag.current = null;
      sheet.current?.classList.remove('is-dragging');
      sheet.current?.style.removeProperty('--drag');
      if (!collapsed && moved > SWIPE_PX) hideSheet();
      else if (collapsed && moved < -SWIPE_PX / 2) showSheet();
    },
  };

  return (
    <div className={`app-shell${sheetHidden ? ' is-sheet-hidden' : ''}`}>
      <div className="panel">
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
            <LanguageSelect />
            <ThemeButton />
          </div>
        </header>
        <aside id="sheet" ref={sheet} className="sheet" aria-labelledby="sheet-title">
          <div className="sheet-handle" {...swipe} onPointerCancel={swipe.onPointerUp}>
            <span className="sheet-grabber" aria-hidden="true" />
            <div className="sheet-head">
              <h2 id="sheet-title" className="sheet-title">
                {t('controls.title')}
              </h2>
              <span className={`mode${mock ? ' is-mock' : ''}`}>
                {t(mock ? 'app.mock' : 'app.live')}
              </span>
            </div>
          </div>
          <div ref={sheetBody} className="sheet-body">
            <div className="sheet-body-inner">
              <p className="instructions">{t('app.instructions')}</p>
              <form
                ref={form}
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
                    <div className="step-body" aria-busy={landscapes.length === 0 && !errorCode}>
                      <label htmlFor="landscape" className="step-title">
                        {t('controls.landscape')}
                      </label>
                      {landscapes.length > 0 ? (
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
                      ) : (
                        <div className={`skeleton skeleton-field${errorCode ? ' is-still' : ''}`}>
                          <span className="visually-hidden">{t('controls.loadingLandscapes')}</span>
                        </div>
                      )}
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
                          ? t('controls.coordinates', {
                              lat: number(point.lat),
                              lon: number(point.lon),
                            })
                          : t('controls.selectPoint')}
                      </p>
                      {hasRelief && view && (
                        <Suspense fallback={null}>
                          <ReliefIgnition
                            landscape={landscape}
                            rows={item.rows}
                            cols={item.cols}
                            disabled={busy}
                            onSelect={select}
                          />
                        </Suspense>
                      )}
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
                      <Suspense fallback={null}>
                        <WindControls
                          direction={direction}
                          point={point}
                          disabled={busy}
                          onDirection={setDirection}
                          onSpeed={setSpeed}
                        />
                      </Suspense>
                      {!validWind && <p className="validation">{t('controls.invalidWind')}</p>}
                      <fieldset className="duration" disabled={busy}>
                        <legend>{t('controls.duration')}</legend>
                        <div className="wind-fields">
                          {(
                            [
                              ['hours', hours, setHours, MAX_HORIZON_MIN / 60],
                              ['minutes', minutes, setMinutes, 59],
                            ] as const
                          ).map(([id, value, set, max]) => (
                            <div className="field" key={id}>
                              <label htmlFor={id}>{t(`controls.${id}`)}</label>
                              <input
                                id={id}
                                type="number"
                                inputMode="numeric"
                                min="0"
                                max={max}
                                step="1"
                                value={value}
                                aria-invalid={horizon === null}
                                aria-describedby="duration-note"
                                onChange={(event) => set(event.target.value)}
                              />
                            </div>
                          ))}
                        </div>
                        {/* Both fields are described by this note, and a change is announced: each
                            field can be valid alone while the two together exceed the cap. */}
                        <div id="duration-note" aria-live="polite">
                          {horizon === null ? (
                            <p className="validation">
                              {t('controls.invalidDuration', {
                                max: number(MAX_HORIZON_MIN / 60),
                              })}
                            </p>
                          ) : (
                            horizonSteps !== null && (
                              <p className="field-note">
                                {t('controls.durationSteps', { steps: number(horizonSteps) })}
                                {horizonSteps > LONG_RUN_STEPS &&
                                  ` ${t('controls.durationLongNote')}`}
                              </p>
                            )
                          )}
                        </div>
                      </fieldset>
                    </div>
                  </li>
                </ol>
                <button
                  className="run-button"
                  type="submit"
                  disabled={!canRun}
                  aria-keyshortcuts={ariaShortcut('Enter')}
                  title={t('controls.runHint', { keys: shortcutKeys('Enter').join('+') })}
                >
                  <span>{t(submitting ? 'controls.submitting' : 'controls.run')}</span>
                  <Keys keys={shortcutKeys('Enter')} />
                </button>
              </form>
              <section className="run-status" aria-live="polite" aria-atomic="true">
                {submitting && <p className="state">{t('controls.submitting')}</p>}
                {run && (
                  <>
                    <h3>{t('status.title')}</h3>
                    <p className={`state is-${run.state}`}>{t(`status.${run.state}`)}</p>
                    {!isTerminal(run.state) && (
                      <div
                        className="progress"
                        role="progressbar"
                        aria-label={t('status.progress')}
                      >
                        <span />
                      </div>
                    )}
                    <p className="run-id" title={run.id}>
                      {/* The id starts with "run_"; the label already says so. */}
                      {t('status.runId', { id: run.id.replace(/^run_/, '') })}
                    </p>
                  </>
                )}
              </section>
              {errorCode && (
                <p className="error" role="alert">
                  {t(i18n.exists(`errors.${errorCode}`) ? `errors.${errorCode}` : 'errors.generic')}
                </p>
              )}
              {pending && !raster && (
                <div className="result result-skeleton" aria-hidden="true">
                  <span className="skeleton skeleton-line is-short" />
                  <span className="skeleton skeleton-row" />
                  <span className="skeleton skeleton-row" />
                  <span className="skeleton skeleton-row" />
                  <span className="skeleton skeleton-legend" />
                </div>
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
                        <Suspense fallback={null}>
                          <ResultTime part="row" scale={raster.time} steps={raster.steps} />
                        </Suspense>
                        {typeof raster.steps === 'number' && (
                          <div>
                            <dt>{t('summary.steps')}</dt>
                            <dd>{number(raster.steps)}</dd>
                          </div>
                        )}
                      </dl>
                    </>
                  )}
                  <Suspense fallback={null}>
                    <ResultTime part="caution" outside={raster.outside} />
                  </Suspense>
                  {raster.frames && (
                    <Suspense fallback={null}>
                      {/* Keyed to the result's own store, so a result restored by Undo gets a
                          fresh control and no playback of the replaced result carries over. */}
                      <TimeControl
                        key={run?.id ?? 'result'}
                        timeline={raster.frames.timeline}
                        store={raster.frames.store}
                        stepS={raster.time?.stepS ?? null}
                      />
                    </Suspense>
                  )}
                  <OverlayControls opacity={opacity} onOpacity={setOpacity} />
                  {/* After the controls, so that the report link does not come between them. */}
                  <Suspense fallback={null}>
                    <ResultTime part="basis" scale={raster.time} />
                  </Suspense>
                  {run && entries.some((entry) => entry.id === run.id) && (
                    <Suspense fallback={null}>
                      <RunLine
                        entry={entries.find((entry) => entry.id === run.id) as HistoryEntry}
                      />
                    </Suspense>
                  )}
                  <button type="button" className="quiet-button" onClick={clearResult}>
                    {t('controls.clear')}
                  </button>
                </section>
              )}
              {entries.length > 0 && (
                <Suspense fallback={null}>
                  <RunList
                    entries={entries}
                    currentId={raster ? run?.id : undefined}
                    disabled={busy || pending}
                    landscapeName={landscapeName}
                    onOpen={openRun}
                  />
                </Suspense>
              )}
              <p className="notice">{t('app.notice')}</p>
            </div>
          </div>
        </aside>
      </div>
      <main className="map-panel">
        {hasRelief && view && reliefOn ? (
          <Suspense fallback={null}>
            <MapRelief
              landscape={landscape}
              rows={item.rows}
              cols={item.cols}
              point={point}
              windSpeed={speed.trim() !== '' && Number(speed) >= 0 ? Number(speed) : null}
              windToward={windToward}
              raster={raster}
              opacity={opacity}
              onSelect={select}
              onUnavailable={() => setReliefOn(false)}
            />
          </Suspense>
        ) : (
          <MapView
            view={view}
            viewPending={landscapes.length === 0 && !errorCode}
            point={point}
            windToward={windToward}
            onSelect={select}
            raster={raster}
            opacity={opacity}
            onError={showError}
          />
        )}
        {raster && <p className="map-notice">{t('app.notice')}</p>}
        <div className="map-actions">
          {hasRelief && (
            <Suspense fallback={null}>
              <ReliefSwitch on={reliefOn} onChange={setReliefOn} />
            </Suspense>
          )}
          <button
            type="button"
            className="map-button command-trigger"
            aria-haspopup="dialog"
            aria-keyshortcuts={ariaShortcut('K')}
            title={t('commands.openHint', { keys: shortcutKeys('K').join('+') })}
            onClick={() => setMenuOpen(true)}
          >
            <svg viewBox="0 0 16 16" aria-hidden="true" focusable="false">
              <path d="M2.5 4h11M2.5 8h11M2.5 12h7" />
            </svg>
            <span className="visually-hidden">{t('commands.open')}</span>
            <Keys keys={shortcutKeys('K')} />
          </button>
        </div>
        {phone && (
          <button
            type="button"
            className="map-button sheet-toggle"
            aria-controls="sheet"
            aria-expanded={!collapsed}
            onClick={() => (collapsed ? showSheet() : hideSheet())}
          >
            <svg viewBox="0 0 16 16" aria-hidden="true" focusable="false">
              <path d={collapsed ? 'M3 10l5-5 5 5' : 'M3 6l5 5 5-5'} />
            </svg>
            <span className="visually-hidden">
              {t(collapsed ? 'controls.showSheet' : 'controls.hideSheet')}
            </span>
          </button>
        )}
      </main>
      <footer className="attribution">
        <nav className="page-links" aria-label={t('app.pages')}>
          {(
            [
              ['/', 'commands.home'],
              ['/guide', 'commands.guide'],
              ['/how-it-works', 'commands.how'],
              ['/method', 'commands.method'],
              ['/cluster', 'commands.cluster'],
            ] as const
          ).map(([to, key]) => (
            <Link key={to} to={to}>
              {t(key)}
            </Link>
          ))}
        </nav>
        <p>{t('attribution.elevation')}</p>
        <p>{t('attribution.landCover')}</p>
        <p>{t('attribution.weather')}</p>
      </footer>
      <UndoToast undo={undo} onUndo={restore} onDismiss={() => setUndo(null)} />
      {menuOpen && <CommandMenu commands={commands} onClose={closeMenu} />}
    </div>
  );
}
