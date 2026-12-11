// SPDX-License-Identifier: GPL-3.0-or-later
// What a result's times rest on (ADR-0029, item 12): the simulated time of the run, the basis in
// words with a link to the calibration report, and a visible caution for a run outside the
// calibrated domain. A run without a time scale says that it is shown in steps only. Loaded with
// the first result: the first screen does not pay for it.
import { useTranslation } from 'react-i18next';
import { basisKind, CALIBRATION_REPORT, formatDuration, type TimeScale } from './moment';

/** The summary row "Simulated time", only for a run with a time scale and a known length. */
function TimeRow({
  scale,
  steps,
}: {
  scale: TimeScale | null;
  steps: number | null;
}): JSX.Element | null {
  const { t } = useTranslation();
  if (!scale || steps === null) return null;
  return (
    <div>
      <dt>{t('summary.time')}</dt>
      <dd>{formatDuration(steps * scale.stepS)}</dd>
    </div>
  );
}

function TimeCaution({ outside }: { outside: boolean }): JSX.Element | null {
  const { t } = useTranslation();
  if (!outside) return null;
  return (
    <div className="time-caution" role="note" aria-labelledby="time-caution-title">
      <p id="time-caution-title" className="time-caution-title">
        {t('time.outsideTitle')}
      </p>
      <p>{t('time.outside')}</p>
    </div>
  );
}

function TimeBasis({ scale }: { scale: TimeScale | null }): JSX.Element {
  const { t, i18n: instance } = useTranslation();
  if (!scale) return <p className="notice time-basis">{t('time.basis.none')}</p>;
  const seconds = new Intl.NumberFormat(instance.resolvedLanguage, {
    maximumFractionDigits: 1,
  }).format(scale.stepS);
  return (
    <p className="notice time-basis">
      {t(`time.basis.${basisKind(scale.basis)}`, { seconds })}{' '}
      <a href={CALIBRATION_REPORT} target="_blank" rel="noreferrer">
        {t('time.basis.link')}
      </a>
    </p>
  );
}

/** `row`: the summary row; `caution`: the outside-domain note, if any; `basis`: the basis. */
export default function ResultTime({
  part,
  scale = null,
  steps = null,
  outside = false,
}: {
  part: 'row' | 'caution' | 'basis';
  scale?: TimeScale | null;
  steps?: number | null;
  outside?: boolean;
}): JSX.Element | null {
  if (part === 'row') return <TimeRow scale={scale} steps={steps} />;
  if (part === 'caution') return <TimeCaution outside={outside} />;
  return <TimeBasis scale={scale} />;
}
