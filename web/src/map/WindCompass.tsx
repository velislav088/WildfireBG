// SPDX-License-Identifier: GPL-3.0-or-later
// The compass for the wind direction (T-035): a dial that is a slider. It writes the same value as
// the numeric field, in degrees clockwise from north, the direction the wind blows TOWARD.
import type { KeyboardEvent, PointerEvent } from 'react';
import { useTranslation } from 'react-i18next';

export const POINTS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'] as const;

export const normalise = (degrees: number): number => ((degrees % 360) + 360) % 360;

/** The index in POINTS of the preset that equals a direction exactly, or -1. */
export function presetIndex(direction: string): number {
  const value = Number(direction);
  const index = normalise(value) / 45;
  return direction.trim() !== '' && value >= 0 && value <= 360 && Number.isInteger(index)
    ? index
    : -1;
}

// One arrow-key press turns the direction by 5 degrees; Page Up and Page Down by 45.
const KEYS: Record<string, (from: number) => number> = {
  ArrowRight: (d) => d + 5,
  ArrowUp: (d) => d + 5,
  ArrowLeft: (d) => d - 5,
  ArrowDown: (d) => d - 5,
  PageUp: (d) => d + 45,
  PageDown: (d) => d - 45,
  Home: () => 0,
};

interface Props {
  /** The field's text, so an invalid or empty field is shown as such. */
  direction: string;
  disabled: boolean;
  onChange: (direction: string) => void;
}

export default function WindCompass({ direction, disabled, onChange }: Props): JSX.Element {
  const { t, i18n } = useTranslation();
  const value = Number(direction);
  const valid = direction.trim() !== '' && value >= 0 && value <= 360;
  const shown = normalise(valid ? value : 0);
  const set = (degrees: number): void => onChange(String(Math.round(normalise(degrees))));

  function fromPointer(event: PointerEvent<HTMLDivElement>): void {
    const box = event.currentTarget.getBoundingClientRect();
    const dx = event.clientX - (box.left + box.width / 2);
    const dy = event.clientY - (box.top + box.height / 2);
    if (!disabled && (dx || dy)) set((Math.atan2(dx, -dy) * 180) / Math.PI);
  }

  return (
    <div
      className="compass"
      role="slider"
      tabIndex={disabled ? -1 : 0}
      aria-label={t('wind.label')}
      aria-valuemin={0}
      aria-valuemax={360}
      aria-valuenow={valid ? Math.round(value) : undefined}
      aria-valuetext={
        valid
          ? `${new Intl.NumberFormat(i18n.resolvedLanguage).format(Math.round(shown))}°, ${t(`wind.names.${POINTS[Math.round(shown / 45) % 8]}`)}`
          : t('controls.invalidWind')
      }
      aria-disabled={disabled}
      onKeyDown={(event: KeyboardEvent<HTMLDivElement>) => {
        const next = KEYS[event.key];
        if (!next || disabled) return;
        event.preventDefault();
        set(next(valid ? shown : 0));
      }}
      onPointerDown={fromPointer}
      onPointerMove={(event) => event.buttons === 1 && fromPointer(event)}
    >
      <svg className="compass-svg" viewBox="0 0 100 100" aria-hidden="true" focusable="false">
        {POINTS.filter((_, i) => i % 2 === 0).map((point, i) => (
          <text
            key={point}
            className="compass-letter"
            x={50 + 31 * Math.sin((i * Math.PI) / 2)}
            y={50 - 31 * Math.cos((i * Math.PI) / 2)}
          >
            {t(`wind.short.${point}`)}
          </text>
        ))}
        {valid && (
          <polygon
            className="compass-needle"
            points="50,24 56,50 44,50"
            transform={`rotate(${shown} 50 50)`}
          />
        )}
        <circle className="compass-hub" cx="50" cy="50" r="3" />
      </svg>
    </div>
  );
}
