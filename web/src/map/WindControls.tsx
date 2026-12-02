// SPDX-License-Identifier: GPL-3.0-or-later
// The wind helpers under the speed and direction fields (T-035): a compass with presets, and a
// button that fills both fields from Open-Meteo's current wind at the ignition point. Loaded on
// demand, with its own text file. It is on the first screen, so the budget counts it.
import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { Point } from '../api/types';
import i18n from '../i18n';
import en from '../i18n/locales/en/wind.json';
import bg from '../i18n/locales/bg/wind.json';
import { fetchCurrentWind, type CurrentWind, type CurrentWindError } from './currentWind';
import WindCompass, { POINTS, presetIndex } from './WindCompass';
import './wind.css';

i18n.addResourceBundle('en', 'translation', en, true, true);
i18n.addResourceBundle('bg', 'translation', bg, true, true);

// Open-Meteo's terms ask for a link to Open-Meteo and one to the licence, shown separately.
const PROVIDER = 'Open-Meteo.com';
const LICENCE = 'CC BY 4.0';

interface Props {
  direction: string;
  point: Point | null;
  /** True while a run is in progress: nothing may change the wind then. */
  disabled: boolean;
  onDirection: (value: string) => void;
  onSpeed: (value: string) => void;
}

type Status = CurrentWind | 'unreachable' | 'range' | null;

export default function WindControls({
  direction,
  point,
  disabled,
  onDirection,
  onSpeed,
}: Props): JSX.Element {
  const { t, i18n: instance } = useTranslation();
  const number = (value: number): string =>
    new Intl.NumberFormat(instance.resolvedLanguage).format(value);
  const [status, setStatus] = useState<Status>(null);
  const [waiting, setWaiting] = useState(false);
  const request = useRef<AbortController | null>(null);
  const checked = presetIndex(direction);

  // A lookup is dropped, and its late answer ignored, as soon as the ignition point moves (a new
  // landscape clears it too) or a run starts: the fields and the arrow must stay as the run used them.
  const key = point ? `${point.lat},${point.lon}` : '';
  useEffect(() => {
    if (!disabled) return;
    request.current?.abort();
    setWaiting(false);
    setStatus(null);
  }, [disabled]);
  useEffect(
    () => () => {
      request.current?.abort();
      setWaiting(false);
      setStatus(null);
    },
    [key],
  );

  async function fill(): Promise<void> {
    if (!point || disabled) return;
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setWaiting(true);
    try {
      const wind = await fetchCurrentWind(point, controller.signal);
      if (controller.signal.aborted) return;
      onSpeed(String(wind.speedMs));
      onDirection(String(wind.towardDeg));
      setStatus(wind);
    } catch (error) {
      if (!controller.signal.aborted) {
        setStatus((error as CurrentWindError).code === 'out_of_range' ? 'range' : 'unreachable');
      }
    }
    if (!controller.signal.aborted) setWaiting(false);
  }

  return (
    <div className="wind-extras">
      <div className="compass-row">
        <WindCompass direction={direction} disabled={disabled} onChange={onDirection} />
      </div>
      <fieldset className="length" disabled={disabled}>
        <legend>{t('wind.presets')}</legend>
        <div className="length-options wind-presets">
          {POINTS.map((name, index) => (
            <label key={name} className="length-option">
              <input
                type="radio"
                name="wind-preset"
                checked={checked === index}
                aria-label={`${t(`wind.names.${name}`)}, ${number(index * 45)}°`}
                onChange={() => onDirection(String(index * 45))}
              />
              <span className="preset-name" aria-hidden="true">
                {t(`wind.short.${name}`)}
              </span>
            </label>
          ))}
        </div>
      </fieldset>
      <div className="current-wind">
        <button
          type="button"
          className="quiet-button"
          disabled={!point || disabled || waiting}
          aria-describedby={point ? undefined : 'current-wind-reason'}
          onClick={() => void fill()}
        >
          {t('wind.button')}
        </button>
        {!point && (
          <p id="current-wind-reason" className="current-wind-message">
            {t('wind.needPoint')}
          </p>
        )}
        <p
          className={`current-wind-message${typeof status === 'string' ? ' is-failed' : ''}`}
          role="status"
        >
          {status && typeof status === 'object'
            ? `${t('wind.done', { speed: number(status.speedMs), direction: number(status.towardDeg) })}${status.clamped ? ` ${t('wind.clamped')}` : ''}`
            : status && t(`wind.${status}`)}
        </p>
        <p className="current-wind-note">
          {t('wind.by')}
          <a href="https://open-meteo.com/" target="_blank" rel="noreferrer">
            {PROVIDER}
          </a>
          (
          <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">
            {LICENCE}
          </a>
          )
        </p>
      </div>
    </div>
  );
}
