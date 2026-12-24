// SPDX-License-Identifier: GPL-3.0-or-later
// The home page's figure (T-088): the Kresna Gorge in relief, with the demo run of the live model
// replayed on it (WIL-199: public/terrain/kresna-demo, baked by scripts/docs/bake_home_demo.py).
// The still of the same run (home-result.png) is the first paint; the relief replaces it once the
// baked terrain has loaded. The replay plays once on arrival, unless the visitor asked for reduced
// motion, and then waits for the play button or the time slider.
import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import figure from '../assets/home-result.png';
import { legendGradient } from '../map/colorRamp';
import { CALIBRATION_REPORT, formatMoment } from '../map/moment';
import Terrain, { type TerrainMode } from '../three/Terrain';
import { hectares, type Land } from '../three/land';
import { DEMO } from './content';

const PLAY_MS = 9000;

export default function HomeRelief({
  format,
}: {
  format: (value: number, digits?: number) => string;
}): JSX.Element {
  const { t } = useTranslation();
  const [land, setLand] = useState<Land | null>(null);
  const [mode, setMode] = useState<TerrainMode>('loading');
  // Nothing shows a step before the relief is ready, and the relief then sets it.
  const [step, setStep] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [cells, setCells] = useState(0);
  const frame = useRef(0);
  const max = land?.meta.demo.max_steps ?? 0;

  useEffect(() => {
    if (!playing) return;
    let start = 0;
    const from = step >= max ? 0 : step;
    const tick = (now: number): void => {
      start ||= now - (from / max) * PLAY_MS;
      const next = Math.min(max, Math.round(((now - start) / PLAY_MS) * max));
      setStep(next);
      if (next >= max) setPlaying(false);
      else frame.current = requestAnimationFrame(tick);
    };
    frame.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame.current);
    // The start point is read once, when playing begins.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [playing, max]);

  const ready = (loaded: Land, how: TerrainMode): void => {
    setLand(loaded);
    setMode(how);
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setStep(loaded.meta.demo.max_steps);
    } else {
      setStep(0);
      setPlaying(true);
    }
  };

  // The time comes from the bake's own step length; a bake without one shows steps only (ADR-0029,
  // item 11).
  const moment = formatMoment(step, max, land?.meta.demo.time_step_s ?? null);
  const area = land ? hectares(cells, land.meta.cell_size_m) : 0;
  const live = mode === '3d' || mode === 'flat';

  return (
    <figure className="home-figure home-relief">
      <Terrain
        className="home-terrain"
        land="kresna-demo"
        poster={figure}
        label={t('home.figure.alt')}
        layers={{ step, scar: false, ignition: mode === 'flat' }}
        moving={playing}
        onReady={ready}
        onShown={setCells}
      />
      {live ? (
        <div className="relief-replay">
          <button
            type="button"
            className="relief-play"
            onClick={() => setPlaying((value) => !value)}
            aria-label={playing ? t('home.figure.pause') : t('home.figure.play')}
          >
            <svg viewBox="0 0 20 20" aria-hidden="true" focusable="false">
              {playing ? <path d="M6 4h3v12H6zM11 4h3v12h-3z" /> : <path d="M6 4l10 6-10 6z" />}
            </svg>
          </button>
          <label className="relief-time">
            <span className="visually-hidden">{t('home.figure.time')}</span>
            <input
              type="range"
              min={0}
              max={max}
              step={1}
              value={step}
              onChange={(event) => {
                setPlaying(false);
                setStep(Number(event.target.value));
              }}
              aria-valuetext={moment}
            />
          </label>
          <p className="relief-readout" aria-live="off">
            <span>{moment}</span>
            <span>{t('home.figure.area', { area: format(Math.round(area / 10) * 10) })}</span>
          </p>
        </div>
      ) : null}
      <div className="home-legend" role="img" aria-label={t('home.figure.legend')}>
        <span className="legend" style={{ background: legendGradient }} />
        <span className="legend-ticks">
          <span>{format(0)}%</span>
          <span>{format(100)}%</span>
        </span>
      </div>
      <figcaption>
        {t('home.figure.caption', {
          members: format(DEMO.members),
          speed: format(DEMO.windSpeed),
          direction: format(DEMO.windToward),
          hours: format(DEMO.hours),
        })}{' '}
        {mode === '3d' ? <>{t('home.figure.drag')} </> : null}
        <a href={CALIBRATION_REPORT} rel="noreferrer">
          {t('time.basis.link')}
        </a>
      </figcaption>
    </figure>
  );
}
