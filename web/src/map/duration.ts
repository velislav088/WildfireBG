// SPDX-License-Identifier: GPL-3.0-or-later
// The run form's duration (ADR-0029, item 10): hours and minutes, sent as `horizon_min`.

/**
 * The longest run the form offers, in simulated minutes: the API's cap. The one place for it:
 * ADR-0029 item 13 lets a GPU measurement lower it to 360.
 */
export const MAX_HORIZON_MIN = 720;

/** One hour: at the calibrated 6 s step that is 600 steps, which any worker can take. */
export const DEFAULT_HORIZON_MIN = 60;

/** Above this many steps only a graphics-card worker takes the run (ADR-0029, item 13). */
export const LONG_RUN_STEPS = 1000;

const WHOLE = /^\d+$/;

/** Whole minutes from the two fields, or null unless they make 1 to MAX_HORIZON_MIN minutes. */
export function parseDuration(hours: string, minutes: string): number | null {
  const [h, m] = [hours.trim(), minutes.trim()];
  if (h === '' && m === '') return null;
  if ((h !== '' && !WHOLE.test(h)) || (m !== '' && !WHOLE.test(m))) return null;
  const [hh, mm] = [Number(h || '0'), Number(m || '0')];
  if (mm > 59) return null;
  const total = hh * 60 + mm;
  return total >= 1 && total <= MAX_HORIZON_MIN ? total : null;
}

/** Steps for a span of minutes at a landscape's step length, rounded up as the API does. */
export function stepsFor(minutes: number, stepS: number): number {
  return Math.ceil((minutes * 60) / stepS);
}
