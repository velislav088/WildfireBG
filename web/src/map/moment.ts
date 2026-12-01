// SPDX-License-Identifier: GPL-3.0-or-later
import i18n from 'i18next';

/**
 * Seconds one simulation step stands for (ADR-0023). The only place that turns steps into time.
 * A test compares it with `time_step_s` in config/spread_model.yaml, and another fails if any other
 * module mentions it.
 */
export const TIME_STEP_S = 12;

/**
 * The moment of a run as text, for the slider, the readouts and the chart: the step, and next to it
 * an approximate time (ADR-0023, point 6). A mean arrival step may be a fraction. The time is worked
 * out from the exact step, never shown to the second, and never without the step.
 */
export function formatMoment(step: number, maxSteps: number): string {
  const language = i18n.resolvedLanguage ?? 'en';
  const number = (value: number, digits = 0): string =>
    new Intl.NumberFormat(language, {
      maximumFractionDigits: digits,
      minimumFractionDigits: digits,
    }).format(value);
  // Rounded half up, as the ADR says (Math.round does that for non-negative numbers).
  const whole = Math.round(step);
  const seconds = step * TIME_STEP_S;
  const minutes = Math.round(seconds / 60);
  let approximate: string;
  if (seconds < 60) approximate = i18n.t('time.lessThanMinute');
  else if (minutes < 90) approximate = i18n.t('time.minutes', { value: number(minutes) });
  else approximate = i18n.t('time.hours', { value: number(Math.round(seconds / 360) / 10, 1) });
  return i18n.t('time.moment', {
    step: number(whole),
    max: number(maxSteps),
    approximate,
  });
}
