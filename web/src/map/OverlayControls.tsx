// SPDX-License-Identifier: GPL-3.0-or-later
import { useTranslation } from 'react-i18next';
import { legendGradient } from './colorRamp';

export default function OverlayControls({
  opacity,
  onOpacity,
}: {
  opacity: number;
  onOpacity: (value: number) => void;
}): JSX.Element {
  const { t, i18n } = useTranslation();
  const percent = (value: number): string =>
    new Intl.NumberFormat(i18n.resolvedLanguage, { style: 'percent' }).format(value);
  return (
    <section className="overlay-controls">
      <h3>{t('overlay.title')}</h3>
      <div
        className="legend"
        role="img"
        aria-label={t('overlay.legend')}
        style={{ background: legendGradient }}
      />
      <p className="hint">{t('overlay.range', { min: percent(0), max: percent(1) })}</p>
      <p className="hint">
        <span className="zero-swatch" aria-hidden="true" />
        {t('overlay.zero', { value: percent(0) })}
      </p>
      <label htmlFor="opacity">{t('overlay.opacity')}</label>
      <input
        id="opacity"
        type="range"
        min="0"
        max="1"
        step="0.05"
        value={opacity}
        onChange={(event) => onOpacity(event.target.valueAsNumber)}
      />
      <output htmlFor="opacity">{t('overlay.opacityValue', { value: percent(opacity) })}</output>
    </section>
  );
}
