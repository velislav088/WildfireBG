// SPDX-License-Identifier: GPL-3.0-or-later
import i18n from '../i18n';
import type { RunRequest, RunTime } from '../api/types';
import en from '../i18n/locales/en/time.json';
import bg from '../i18n/locales/bg/time.json';

// The text of times and of the time control, loaded with them (time.json): the map's first screen
// does not pay for it.
i18n.addResourceBundle('en', 'translation', en, true, true);
i18n.addResourceBundle('bg', 'translation', bg, true, true);

/** The calibration report (ADR-0029, item 6), linked wherever the app shows a time. */
export const CALIBRATION_REPORT =
  'https://github.com/velislav088/WildfireBG/blob/main/docs/model/calibration.md';

/**
 * A run's time scale (ADR-0029, item 12): the seconds one step stands for, the basis of that
 * length, and whether the run lies outside the calibrated domain. It always comes from the run
 * itself; the app holds no step length of its own.
 */
export interface TimeScale {
  stepS: number;
  /** Null when the API left `time_basis` out: the basis is then unknown. */
  basis: string | null;
  outside: boolean;
}

/** Whether the run is flagged outside the calibrated domain; read on its own (docs/api.md). */
export function outsideDomain(source: RunTime | null | undefined): boolean {
  return source?.outside_calibrated_domain === true;
}

/**
 * The run's time scale, or null when its step length is absent or not valid. docs/api.md leaves
 * out each invalid field on its own, so each is read on its own: a missing basis keeps the step.
 */
export function timeScale(source: RunTime | null | undefined): TimeScale | null {
  const stepS = source?.time_step_s;
  const basis = source?.time_basis;
  if (typeof stepS !== 'number' || !Number.isFinite(stepS) || stepS <= 0) return null;
  return {
    stepS,
    basis: typeof basis === 'string' && basis !== '' ? basis : null,
    outside: outsideDomain(source),
  };
}

/** `calibrated-…` (ADR-0029), `approximate-…` (a run made before it), or a basis the app does
 *  not know or was not given. */
export function basisKind(basis: string | null): 'calibrated' | 'approximate' | 'other' {
  if (basis?.startsWith('calibrated')) return 'calibrated';
  if (basis?.startsWith('approximate')) return 'approximate';
  return 'other';
}

/**
 * The run's length in steps: `max_steps` as sent, or `horizon_min` converted with the run's own
 * step, rounded up as the API does (ADR-0029, item 10). Null when neither can be known.
 */
export function runSteps(
  request: Pick<RunRequest, 'max_steps' | 'horizon_min'>,
  scale: TimeScale | null,
): number | null {
  const { max_steps: steps, horizon_min: minutes } = request;
  if (typeof steps === 'number' && Number.isInteger(steps) && steps > 0) return steps;
  if (typeof minutes === 'number' && Number.isInteger(minutes) && minutes > 0 && scale)
    return Math.ceil((minutes * 60) / scale.stepS);
  return null;
}

function number(value: number): string {
  return new Intl.NumberFormat(i18n.resolvedLanguage ?? 'en', { maximumFractionDigits: 0 }).format(
    value,
  );
}

/** A span of simulated time in hours and minutes, always marked approximate ("≈ 2 h 5 min"). */
export function formatDuration(seconds: number): string {
  if (seconds < 60) return i18n.t('time.lessThanMinute');
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return i18n.t('time.minutes', { value: number(minutes) });
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return rest === 0
    ? i18n.t('time.hours', { value: number(hours) })
    : i18n.t('time.hoursMinutes', { hours: number(hours), minutes: number(rest) });
}

/**
 * The moment of a run as text, for the slider, the readouts and the chart: the step, and next to
 * it the approximate time from the run's own step length. A mean arrival step may be a fraction:
 * the step is rounded half up, and the time is worked out from the exact step. Without a step
 * length (`stepS` null) only the step is shown.
 */
export function formatMoment(step: number, maxSteps: number, stepS: number | null): string {
  const values = { step: number(Math.round(step)), max: number(maxSteps) };
  if (stepS === null) return i18n.t('time.momentSteps', values);
  return i18n.t('time.moment', { ...values, approximate: formatDuration(step * stepS) });
}
