// SPDX-License-Identifier: GPL-3.0-or-later
// The cluster page (T-065): the machines that compute the simulations, what each is doing, the
// queue, and the totals so far. It is the visible proof that the work is spread over several
// machines, and a juror can open it on a phone. Own route, own text file, own stylesheet; the home
// and map pages load none of it (src/Root.tsx, npm run check:budget).
import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { TFunction } from 'i18next';
import type { Api, Worker } from '../api/types';
import i18n from '../i18n';
import en from '../i18n/locales/en/cluster.json';
import bg from '../i18n/locales/bg/cluster.json';
import { Link } from '../router';
import LanguageSelect from '../ui/LanguageSelect';
import ThemeButton from '../ui/ThemeButton';
import {
  deviceKind,
  formatClock,
  formatDuration,
  gpuName,
  MEASURED_SPEEDUP,
  splitRuns,
} from './format';
import { useCluster } from './useCluster';
import './cluster.css';

// This page's text is its own file, loaded with the page and not with the first screen.
i18n.addResourceBundle('en', 'translation', en, true, true);
i18n.addResourceBundle('bg', 'translation', bg, true, true);

function deviceLabel(device: string | null, t: TFunction): string {
  const kind = deviceKind(device);
  if (kind === 'cpu') return t('cluster.machines.cpu');
  if (kind === 'gpu') return t('cluster.machines.gpu', { name: gpuName(device as string) });
  return t('cluster.machines.unverified');
}

export default function Cluster({ api }: { api: Api }): JSX.Element {
  const { t, i18n: instance } = useTranslation();
  const language = instance.resolvedLanguage ?? 'en';
  const { settled, workers, stats, failed, updatedAt, refresh } = useCluster(api);
  const number = (value: number): string => new Intl.NumberFormat(language).format(value);

  useEffect(() => {
    document.title = `${t('app.title')}: ${t('cluster.title')}`;
    return () => {
      document.title = t('app.title');
    };
  }, [t, language]);

  // A polite spoken note when a machine changes state, so a person who cannot see the dots
  // learns that a worker went offline. The first answer announces nothing.
  const seen = useRef<Map<string, Worker['state']> | null>(null);
  const [announcement, setAnnouncement] = useState('');
  useEffect(() => {
    if (!workers) return;
    const now = new Map(workers.map((worker) => [worker.name, worker.state] as const));
    const before = seen.current;
    seen.current = now;
    if (!before) return;
    const changes = workers
      .filter((worker) => before.get(worker.name) !== worker.state)
      .map((worker) =>
        t('cluster.status.changed', {
          name: worker.name,
          state: t(`cluster.machines.state.${worker.state}`),
        }),
      );
    if (changes.length) setAnnouncement(changes.join(' '));
  }, [workers, t]);

  const split = workers && stats ? splitRuns(stats.computed_runs, workers) : null;
  const decimal = (value: number): string =>
    new Intl.NumberFormat(language, { maximumFractionDigits: 1 }).format(value);
  const clock = updatedAt === null ? '' : formatClock(updatedAt, language);

  return (
    <div className="home cluster">
      <header className="home-header">
        <Link to="/" className="brand" aria-label={`${t('app.title')}: ${t('cluster.homeLink')}`}>
          <svg className="brand-mark" viewBox="0 0 40 40" aria-hidden="true" focusable="false">
            <ellipse cx="20" cy="21" rx="17" ry="13" />
            <ellipse cx="19" cy="21" rx="11.5" ry="8.5" />
            <ellipse cx="18" cy="21" rx="6" ry="4.5" />
            <circle className="brand-ember" cx="17" cy="21" r="2.6" />
          </svg>
          <span className="wordmark">{t('app.title')}</span>
        </Link>
        <div className="masthead-tools">
          <LanguageSelect />
          <ThemeButton />
        </div>
      </header>
      {/* The same row of page links as under the map (T-095), so the reading pages are one click away. */}
      <nav className="home-main page-links cluster-pages" aria-label={t('app.pages')}>
        {(
          [
            ['/', 'commands.home'],
            ['/guide', 'commands.guide'],
            ['/how-it-works', 'commands.how'],
            ['/method', 'commands.method'],
            ['/map', 'app.map'],
          ] as const
        ).map(([to, key]) => (
          <Link key={to} to={to}>
            {t(key)}
          </Link>
        ))}
      </nav>

      <main className="home-main">
        <section className="cluster-intro" aria-labelledby="cluster-title">
          <h1 id="cluster-title" className="home-title">
            {t('cluster.title')}
          </h1>
          <p className="home-lede">{t('cluster.lede')}</p>
          <Link to="/map" className="button-primary">
            {t('cluster.mapLink')}
          </Link>
        </section>

        <p className="visually-hidden" role="status">
          {announcement}
        </p>

        {!settled && (
          <p className="cluster-note" role="status">
            {t('cluster.status.loading')}
          </p>
        )}

        {settled && failed && workers === null && (
          <div className="cluster-error" role="alert">
            <h2>{t('cluster.status.errorTitle')}</h2>
            <p>{t('cluster.status.errorText')}</p>
            <button type="button" className="cluster-retry" onClick={refresh}>
              {t('cluster.status.retry')}
            </button>
          </div>
        )}

        {settled && failed && workers !== null && (
          <p className="cluster-note cluster-stale" role="status">
            {t('cluster.status.stale', { time: clock })}
          </p>
        )}

        {workers !== null && stats !== null && (
          <>
            <section className="home-section" aria-labelledby="cluster-totals">
              <h2 id="cluster-totals">{t('cluster.totals.title')}</h2>
              <dl className="cluster-totals">
                <div>
                  <dt>{t('cluster.totals.runs')}</dt>
                  <dd data-testid="total-runs">{number(stats.computed_runs)}</dd>
                </div>
                <div>
                  <dt>{t('cluster.totals.members')}</dt>
                  <dd data-testid="total-members">{number(stats.members_simulated)}</dd>
                </div>
                <div>
                  <dt>{t('cluster.totals.queue')}</dt>
                  <dd data-testid="queue-length">{number(stats.queue_length)}</dd>
                </div>
              </dl>
              {split !== null && split.other > 0 && (
                <p className="cluster-note" data-testid="runs-split">
                  {t('cluster.totals.split', {
                    listed: number(split.listed),
                    other: number(split.other),
                  })}
                </p>
              )}
            </section>

            <section className="home-section" aria-labelledby="cluster-machines">
              <h2 id="cluster-machines">{t('cluster.machines.title')}</h2>
              {workers.length === 0 ? (
                <p className="cluster-note" data-testid="cluster-empty">
                  {t('cluster.machines.empty')}
                </p>
              ) : (
                <ul className="cluster-workers">
                  {workers.map((worker) => (
                    <li
                      key={worker.name}
                      className="cluster-worker"
                      data-testid="worker"
                      data-state={worker.state}
                    >
                      <div className="cluster-worker-head">
                        <span
                          className={`cluster-dot cluster-dot-${worker.state}`}
                          aria-hidden="true"
                        />
                        <h3>{worker.name}</h3>
                        <span className="cluster-state">
                          {t(`cluster.machines.state.${worker.state}`)}
                        </span>
                      </div>
                      <dl className="cluster-facts">
                        <div>
                          <dt>{t('cluster.machines.device')}</dt>
                          <dd>{deviceLabel(worker.device, t)}</dd>
                        </div>
                        <div>
                          <dt>{t('cluster.machines.completed')}</dt>
                          <dd>{number(worker.completed_runs)}</dd>
                        </div>
                        <div>
                          <dt>{t('cluster.machines.median')}</dt>
                          <dd>
                            {worker.median_run_ms === null
                              ? t('cluster.machines.noneYet')
                              : formatDuration(worker.median_run_ms, language)}
                          </dd>
                        </div>
                        <div>
                          {worker.state === 'offline' && worker.offline_since ? (
                            <>
                              <dt>{t('cluster.machines.offlineSince')}</dt>
                              <dd>
                                <time dateTime={worker.offline_since}>
                                  {formatClock(Date.parse(worker.offline_since), language)}
                                </time>
                              </dd>
                            </>
                          ) : (
                            <>
                              <dt>{t('cluster.machines.lastSeen')}</dt>
                              <dd>
                                {t('cluster.machines.ago', {
                                  time: formatDuration(worker.heartbeat_age_s * 1000, language, {
                                    subSecond: false,
                                  }),
                                })}
                              </dd>
                            </>
                          )}
                        </div>
                      </dl>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className="home-section" aria-labelledby="cluster-compare">
              <h2 id="cluster-compare">{t('cluster.compare.title')}</h2>
              <p className="cluster-caption">{t('cluster.compare.caption')}</p>
              {/* No bars and no ranking (T-094): the medians above mix runs of different sizes. */}
              {workers.length > 0 && (
                <dl className="cluster-compare" data-testid="compare">
                  {workers.map((worker) => (
                    <div key={worker.name} data-testid="compare-row">
                      <dt>{worker.name}</dt>
                      <dd>{t('cluster.compare.notComparable')}</dd>
                    </div>
                  ))}
                </dl>
              )}
              <p className="cluster-verdict" data-testid="compare-verdict">
                {t('cluster.compare.measured', {
                  low: decimal(MEASURED_SPEEDUP.low),
                  high: decimal(MEASURED_SPEEDUP.high),
                  model: MEASURED_SPEEDUP.model,
                })}
              </p>
            </section>

            <p className="cluster-updated">{t('cluster.status.updated', { time: clock })}</p>
          </>
        )}
      </main>
    </div>
  );
}
