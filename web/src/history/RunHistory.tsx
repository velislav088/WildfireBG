// SPDX-License-Identifier: GPL-3.0-or-later
// The result line and the list of recent runs (T-037). Loaded with the first result, not with the
// first screen, and with its own text file and stylesheet (npm run check:budget).
import { useTranslation } from 'react-i18next';
import type { TFunction } from 'i18next';
import { deviceKind, formatDuration, gpuName } from '../cluster/format';
import i18n from '../i18n';
import en from '../i18n/locales/en/history.json';
import bg from '../i18n/locales/bg/history.json';
import { Link } from '../router';
import { formatMoment, runDuration } from './entries';
import type { HistoryEntry } from './sessionRuns';
import './history.css';

i18n.addResourceBundle('en', 'translation', en, true, true);
i18n.addResourceBundle('bg', 'translation', bg, true, true);

function deviceText(device: string | null, t: TFunction): string | null {
  const kind = deviceKind(device);
  if (kind === 'cpu') return t('history.cpu');
  if (kind === 'gpu') return t('history.gpu', { name: gpuName(device as string) });
  return null;
}

/** Where a run was computed: the worker's public name and the device, whichever are known. */
function whereText(entry: HistoryEntry, t: TFunction): string | null {
  const device = deviceText(entry.device, t);
  if (entry.worker && device) return t('history.workerDevice', { worker: entry.worker, device });
  return entry.worker ?? device;
}

interface Zone {
  /** An IANA time zone for the tests; the browser's own by default. */
  timeZone?: string;
}

/** "Computed on <date> on <worker, device> in <time>", linked to the cluster page. */
export function RunLine({ entry, timeZone }: { entry: HistoryEntry } & Zone): JSX.Element {
  const { t, i18n: instance } = useTranslation();
  const language = instance.resolvedLanguage ?? 'en';
  const moment = entry.finishedAt ? formatMoment(entry.finishedAt, language, timeZone) : null;
  const where = whereText(entry, t);
  const duration = runDuration(entry);
  const spoken = duration ? formatDuration(duration.ms, language) : null;
  return (
    <p className="run-line">
      <Link to="/cluster">
        {t('history.computed')}
        {moment && (
          <>
            {' '}
            {t('history.onDate')} <time dateTime={entry.finishedAt as string}>{moment}</time>
          </>
        )}
        {where && <> {t('history.onDevice', { where })}</>}
        {spoken && (
          <>
            {' '}
            {t(duration?.measured ? 'history.inTimeWall' : 'history.inTime', { duration: spoken })}
          </>
        )}
      </Link>
    </p>
  );
}

interface ListProps extends Zone {
  entries: HistoryEntry[];
  currentId: string | undefined;
  disabled: boolean;
  landscapeName: (id: string) => string;
  onOpen: (entry: HistoryEntry) => void;
}

/** The last runs of this session, newest first. Choosing one shows its result again. */
export function RunList({
  entries,
  currentId,
  disabled,
  landscapeName,
  onOpen,
  timeZone,
}: ListProps): JSX.Element {
  const { t, i18n: instance } = useTranslation();
  const language = instance.resolvedLanguage ?? 'en';
  const number = (value: number): string =>
    new Intl.NumberFormat(language, { maximumFractionDigits: 5 }).format(value);
  return (
    <section className="run-history" aria-labelledby="run-history-title">
      <h3 id="run-history-title">{t('history.title')}</h3>
      <p className="hint">{t('history.hint')}</p>
      <ol className="run-list">
        {entries.map((entry) => {
          const moment = entry.finishedAt
            ? formatMoment(entry.finishedAt, language, timeZone)
            : null;
          const device = deviceText(entry.device, t);
          const duration = runDuration(entry);
          const current = entry.id === currentId;
          return (
            <li key={entry.id}>
              <button
                type="button"
                className="run-item"
                aria-current={current ? 'true' : undefined}
                disabled={disabled && !current}
                onClick={() => {
                  if (!current) onOpen(entry);
                }}
              >
                <span className="run-item-main">
                  {moment ? (
                    <time dateTime={entry.finishedAt as string}>{moment}</time>
                  ) : (
                    <span>{entry.id}</span>
                  )}
                  <span>{landscapeName(entry.landscape)}</span>
                </span>
                <span className="run-item-detail">
                  <span>
                    {t('summary.windValue', {
                      speed: number(entry.speed),
                      direction: number(entry.direction),
                    })}
                  </span>
                  {device && <span>{device}</span>}
                  {duration && (
                    <span>
                      {formatDuration(duration.ms, language)}
                      {duration.measured ? ` ${t('history.measuredMark')}` : ''}
                    </span>
                  )}
                </span>
              </button>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
