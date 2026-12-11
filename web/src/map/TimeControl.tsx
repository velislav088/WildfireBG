// SPDX-License-Identifier: GPL-3.0-or-later
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { useTranslation } from 'react-i18next';
import { formatMoment } from './moment';
import type { StepStore } from './stepStore';
import { addedRecently, areaAt, chartPath, markerX, type Timeline } from './timeline';

/** Playing the whole run takes about this long, whatever its length in steps. */
const PLAY_MS = 10_000;
const CHART_W = 240;
const CHART_H = 64;

export default function TimeControl({
  timeline,
  store,
  stepS,
}: {
  timeline: Timeline;
  store: StepStore;
  /** Seconds per step from the run itself (ADR-0029), or null: then only steps are shown. */
  stepS: number | null;
}): JSX.Element {
  const { t, i18n } = useTranslation();
  const step = useSyncExternalStore(store.subscribe, store.get);
  const [playing, setPlaying] = useState(false);
  // Until something has played, the button offers Play, even though the slider starts at the end.
  const [played, setPlayed] = useState(false);
  const frame = useRef(0);
  const { maxSteps } = timeline;

  const stop = useCallback(() => {
    cancelAnimationFrame(frame.current);
    setPlaying(false);
  }, []);

  const play = useCallback(() => {
    // Never run two playback loops: drop any frame a previous start left scheduled.
    cancelAnimationFrame(frame.current);
    // From the end, play again from the start. Otherwise carry on from where the slider is.
    const from = store.get() >= maxSteps ? 0 : store.get();
    const startedAt = performance.now();
    store.set(from);
    setPlaying(true);
    setPlayed(true);
    const tick = (now: number): void => {
      const next = from + ((now - startedAt) / PLAY_MS) * maxSteps;
      if (next >= maxSteps) {
        store.set(maxSteps);
        setPlaying(false);
        return;
      }
      store.set(next);
      frame.current = requestAnimationFrame(tick);
    };
    frame.current = requestAnimationFrame(tick);
  }, [maxSteps, store]);

  useEffect(() => () => cancelAnimationFrame(frame.current), []);

  // The moment goes to the screen reader at most once a second, whatever moves the slider.
  const [announced, setAnnounced] = useState('');
  const lastAnnounced = useRef(0);
  const pending = useRef<number | null>(null);
  const moment = formatMoment(step, maxSteps, stepS);
  useEffect(() => {
    const now = Date.now();
    const wait = 1000 - (now - lastAnnounced.current);
    if (wait <= 0) {
      lastAnnounced.current = now;
      setAnnounced(moment);
    } else if (pending.current === null) {
      pending.current = window.setTimeout(() => {
        pending.current = null;
        lastAnnounced.current = Date.now();
        setAnnounced(formatMoment(store.get(), maxSteps, stepS));
      }, wait);
    }
  }, [moment, maxSteps, stepS, store]);
  useEffect(
    () => () => {
      if (pending.current !== null) clearTimeout(pending.current);
    },
    [],
  );

  const hectares = (value: number): string =>
    t('time.hectares', {
      value: new Intl.NumberFormat(i18n.resolvedLanguage, {
        maximumFractionDigits: value >= 100 ? 0 : 1,
      }).format(value),
    });
  const area = areaAt(timeline, step);
  const added = addedRecently(timeline, step);
  const label = playing
    ? t('time.pause')
    : played && step >= maxSteps
      ? t('time.replay')
      : t('time.play');
  const x = markerX(timeline, step, CHART_W);

  return (
    <section className="time-control" aria-labelledby="time-title">
      <h3 id="time-title">{t('time.title')}</h3>
      <p className="hint">{t('time.typical')}</p>
      <div className="time-row">
        <button
          type="button"
          className="time-play"
          onClick={() => (playing ? stop() : play())}
          aria-label={label}
        >
          <span aria-hidden="true" className={playing ? 'icon-pause' : 'icon-play'} />
        </button>
        <input
          type="range"
          className="time-slider"
          aria-label={t('time.slider')}
          min={0}
          max={maxSteps}
          step={1}
          value={Math.round(step)}
          aria-valuetext={moment}
          onChange={(event) => {
            stop();
            store.set(event.target.valueAsNumber);
          }}
        />
      </div>
      {/* Plain text, not <output>: that is a live region, and it would announce every frame of
          playback. The slider's value text and the throttled region below speak the moment. */}
      <p className="time-moment">{moment}</p>
      <dl className="time-readouts">
        <div>
          <dt>{t('time.burnedSoFar')}</dt>
          <dd>{hectares(area)}</dd>
        </div>
        <div>
          <dt>{t('time.addedRecent')}</dt>
          <dd>{hectares(added)}</dd>
        </div>
      </dl>
      <svg
        className="time-chart"
        viewBox={`0 0 ${CHART_W} ${CHART_H}`}
        role="img"
        aria-label={t('time.chart', {
          start: hectares(areaAt(timeline, 0)),
          middle: hectares(areaAt(timeline, maxSteps / 2)),
          end: hectares(areaAt(timeline, maxSteps)),
        })}
      >
        <path className="time-chart-line" d={chartPath(timeline, CHART_W, CHART_H)} />
        <line className="time-chart-marker" x1={x} x2={x} y1={0} y2={CHART_H} />
      </svg>
      <p className="visually-hidden" aria-live="polite">
        {announced}
      </p>
    </section>
  );
}
