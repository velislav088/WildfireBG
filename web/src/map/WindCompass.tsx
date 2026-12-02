// SPDX-License-Identifier: GPL-3.0-or-later
// The compass for the wind direction (T-035): a dial that is a slider, and eight presets that are
// one group of radio buttons. Both write the same value as the numeric field, in degrees
// clockwise from north, the direction the wind blows TOWARD (docs/api.md).
import { useRef } from 'react';
import type { KeyboardEvent, PointerEvent } from 'react';
import { useTranslation } from 'react-i18next';

export const POINTS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'] as const;
/** One arrow-key press turns the direction by this many degrees; Page Up and Page Down by 45. */
const STEP = 5;
const BIG_STEP = 45;

export const normalise = (degrees: number): number => ((degrees % 360) + 360) % 360;

/** The index in POINTS of the preset that equals a direction exactly, or -1. */
export function presetIndex(direction: string): number {
  if (direction.trim() === '') return -1;
  const value = Number(direction);
  if (!Number.isFinite(value) || value < 0 || value > 360) return -1;
  const index = normalise(value) / 45;
  return Number.isInteger(index) ? index : -1;
}

interface Props {
  /** The field's text, so an invalid or empty field is shown as such. */
  direction: string;
  disabled: boolean;
  onChange: (direction: string) => void;
}

export default function WindCompass({ direction, disabled, onChange }: Props): JSX.Element {
  const { t, i18n } = useTranslation();
  const dial = useRef<HTMLDivElement>(null);
  const dragging = useRef(false);
  const value = Number(direction);
  const valid = direction.trim() !== '' && Number.isFinite(value) && value >= 0 && value <= 360;
  const shown = valid ? normalise(value) : 0;
  const number = (n: number): string => new Intl.NumberFormat(i18n.resolvedLanguage).format(n);
  const nearest = POINTS[Math.round(shown / 45) % 8];
  const set = (degrees: number): void => onChange(String(Math.round(normalise(degrees))));

  function onKeyDown(event: KeyboardEvent<HTMLDivElement>): void {
    if (disabled) return;
    const base = valid ? shown : 0;
    const change: Record<string, () => number> = {
      ArrowRight: () => base + STEP,
      ArrowUp: () => base + STEP,
      ArrowLeft: () => base - STEP,
      ArrowDown: () => base - STEP,
      PageUp: () => base + BIG_STEP,
      PageDown: () => base - BIG_STEP,
      Home: () => 0,
    };
    const next = change[event.key];
    if (!next) return;
    event.preventDefault();
    set(next());
  }

  function fromPointer(event: PointerEvent<HTMLDivElement>): void {
    const box = dial.current?.getBoundingClientRect();
    if (!box) return;
    const dx = event.clientX - (box.left + box.width / 2);
    const dy = event.clientY - (box.top + box.height / 2);
    if (dx === 0 && dy === 0) return;
    set((Math.atan2(dx, -dy) * 180) / Math.PI);
  }

  return (
    <div
      ref={dial}
      className="compass"
      role="slider"
      tabIndex={disabled ? -1 : 0}
      aria-label={t('wind.compass.label')}
      aria-orientation="horizontal"
      aria-valuemin={0}
      aria-valuemax={360}
      aria-valuenow={valid ? Math.round(value) : undefined}
      aria-valuetext={
        valid
          ? t('wind.compass.valueText', {
              degrees: number(Math.round(shown)),
              name: t(`wind.names.${nearest}`),
            })
          : t('wind.compass.invalid')
      }
      aria-disabled={disabled}
      onKeyDown={onKeyDown}
      onPointerDown={(event) => {
        if (disabled) return;
        dragging.current = true;
        event.currentTarget.setPointerCapture?.(event.pointerId);
        fromPointer(event);
      }}
      onPointerMove={(event) => {
        if (dragging.current && !disabled) fromPointer(event);
      }}
      onPointerUp={() => {
        dragging.current = false;
      }}
      onPointerCancel={() => {
        dragging.current = false;
      }}
    >
      <svg className="compass-svg" viewBox="0 0 100 100" aria-hidden="true" focusable="false">
        {POINTS.map((point, index) => (
          <line
            key={point}
            className="compass-tick"
            x1="50"
            y1="4"
            x2="50"
            y2={index % 2 === 0 ? 8 : 6}
            transform={`rotate(${index * 45} 50 50)`}
          />
        ))}
        <text className="compass-letter" x="50" y="19">
          {t('wind.short.N')}
        </text>
        <text className="compass-letter" x="81" y="50">
          {t('wind.short.E')}
        </text>
        <text className="compass-letter" x="50" y="81">
          {t('wind.short.S')}
        </text>
        <text className="compass-letter" x="19" y="50">
          {t('wind.short.W')}
        </text>
        {valid && (
          <g className="compass-needle" transform={`rotate(${shown} 50 50)`}>
            <polygon points="50,26 56,50 44,50" />
          </g>
        )}
        <circle className="compass-hub" cx="50" cy="50" r="3" />
      </svg>
    </div>
  );
}
