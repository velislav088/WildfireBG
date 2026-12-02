// SPDX-License-Identifier: GPL-3.0-or-later
// The wind helpers under the speed and direction fields (T-035): a compass with presets, and a
// button that fills both fields from Open-Meteo's current wind at the ignition point. Loaded on
// demand, with its own text file, so the first screen stays inside its budget.
import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { Point } from '../api/types';
import i18n from '../i18n';
import en from '../i18n/locales/en/wind.json';
import bg from '../i18n/locales/bg/wind.json';
import { CurrentWindError, fetchCurrentWind, type CurrentWind } from './currentWind';
import WindCompass, { POINTS, normalise, presetIndex } from './WindCompass';
import './wind.css';

i18n.addResourceBundle('en', 'translation', en, true, true);
i18n.addResourceBundle('bg', 'translation', bg, true, true);

interface Props {
  direction: string;
  point: Point | null;
  disabled: boolean;
  onDirection: (value: string) => void;
  onSpeed: (value: string) => void;
}

type Status =
  | { kind: 'idle' }
  | { kind: 'loading' }
  | { kind: 'done'; wind: CurrentWind }
  | { kind: 'failed'; reason: 'unreachable' | 'bad_response' | 'out_of_range' };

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
  const [status, setStatus] = useState<Status>({ kind: 'idle' });
  const request = useRef<AbortController | null>(null);
  const checked = presetIndex(direction);
  const value = Number(direction);
  const known = direction.trim() !== '' && Number.isFinite(value) && value >= 0 && value <= 360;

  // A late answer is ignored once the ignition point moves, and nothing is left running on unmount.
  const key = point ? `${point.lat},${point.lon}` : '';
  useEffect(() => {
    return () => {
      request.current?.abort();
      request.current = null;
      setStatus({ kind: 'idle' });
    };
  }, [key]);

  async function fillFromCurrentWind(): Promise<void> {
    if (!point || disabled) return;
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setStatus({ kind: 'loading' });
    try {
      const wind = await fetchCurrentWind(point, controller.signal);
      if (controller.signal.aborted) return;
      onSpeed(String(wind.speedMs));
      onDirection(String(wind.towardDeg));
      setStatus({ kind: 'done', wind });
    } catch (error) {
      if (controller.signal.aborted) return;
      setStatus({
        kind: 'failed',
        reason: error instanceof CurrentWindError ? error.code : 'unreachable',
      });
    } finally {
      if (request.current === controller) request.current = null;
    }
  }

  const reasonId = 'current-wind-reason';
  return (
    <div className="wind-extras">
      <div className="compass-row">
        <WindCompass direction={direction} disabled={disabled} onChange={onDirection} />
        <p className="compass-readout">
          <strong>
            {known
              ? t('wind.compass.readout', { degrees: number(Math.round(normalise(value))) })
              : t('wind.compass.invalid')}
          </strong>
          {t('wind.compass.convention')}
        </p>
      </div>
      <fieldset className="length" disabled={disabled}>
        <legend>{t('wind.presets.label')}</legend>
        <div className="length-options wind-presets">
          {POINTS.map((point_, index) => (
            <label key={point_} className="length-option">
              <input
                type="radio"
                name="wind-preset"
                checked={checked === index}
                aria-label={t('wind.presets.option', {
                  name: t(`wind.names.${point_}`),
                  degrees: number(index * 45),
                })}
                onChange={() => onDirection(String(index * 45))}
              />
              <span className="length-name" aria-hidden="true">
                {t(`wind.short.${point_}`)}
              </span>
            </label>
          ))}
        </div>
      </fieldset>
      <div className="current-wind">
        <button
          type="button"
          className="quiet-button"
          disabled={!point || disabled || status.kind === 'loading'}
          aria-describedby={point ? undefined : reasonId}
          onClick={() => void fillFromCurrentWind()}
        >
          {t('wind.current.button')}
        </button>
        {!point && (
          <p id={reasonId} className="current-wind-message">
            {t('wind.current.needPoint')}
          </p>
        )}
        <p
          className={`current-wind-message${status.kind === 'failed' ? ' is-failed' : ''}`}
          role="status"
        >
          {status.kind === 'loading' && t('wind.current.loading')}
          {status.kind === 'done' &&
            t(status.wind.clamped ? 'wind.current.doneClamped' : 'wind.current.done', {
              speed: number(status.wind.speedMs),
              direction: number(status.wind.towardDeg),
            })}
          {status.kind === 'failed' && t(`wind.current.${status.reason}`)}
        </p>
        <p className="current-wind-note">
          {t('wind.current.note')}
          <a href="https://open-meteo.com" target="_blank" rel="noreferrer">
            {t('wind.current.attribution')}
          </a>
        </p>
      </div>
    </div>
  );
}
