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
      <div className="legend-ticks">
        {[0, 0.25, 0.5, 0.75, 1].map((value) => (
          <span key={value}>{percent(value)}</span>
        ))}
      </div>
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
        aria-valuetext={t('overlay.opacityValue', { value: percent(opacity) })}
        onChange={(event) => onOpacity(event.target.valueAsNumber)}
      />
      <output htmlFor="opacity">{t('overlay.opacityValue', { value: percent(opacity) })}</output>
    </section>
  );
}
