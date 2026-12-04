// SPDX-License-Identifier: GPL-3.0-or-later
// The frame of the reading pages (T-067, T-088): the guide, how the model works, the method and its
// validation, and the Kresna 2017 comparison. The frame (header, page links, the way on) is one lazy
// chunk; each page is another, with its own text file. The home and map pages load none of it
// (src/Root.tsx).
import { Suspense, lazy, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import i18n from '../i18n';
import en from '../i18n/locales/en/learn.json';
import bg from '../i18n/locales/bg/learn.json';
import { Link } from '../router';
import LanguageSelect from '../ui/LanguageSelect';
import ThemeButton from '../ui/ThemeButton';
import './learn.css';

i18n.addResourceBundle('en', 'translation', en, true, true);
i18n.addResourceBundle('bg', 'translation', bg, true, true);

export type LearnPage = 'guide' | 'how' | 'method' | 'kresna';

export const PAGE_PATHS: Record<LearnPage, string> = {
  guide: '/guide',
  how: '/how-it-works',
  method: '/method',
  kresna: '/kresna',
};
const ORDER: LearnPage[] = ['guide', 'how', 'method', 'kresna'];

const PAGES = {
  guide: lazy(() => import('./Guide')),
  how: lazy(() => import('./HowItWorks')),
  method: lazy(() => import('./Method')),
  kresna: lazy(() => import('./Kresna')),
};

export default function Learn({ page }: { page: LearnPage }): JSX.Element {
  const { t, i18n: instance } = useTranslation();
  const Page = PAGES[page];
  const index = ORDER.indexOf(page);
  const next = ORDER[index + 1];
  const previous = ORDER[index - 1];

  useEffect(() => {
    document.title = `${t('app.title')}: ${t(`learn.pages.${page}`)}`;
    return () => {
      document.title = t('app.title');
    };
  }, [t, page, instance.resolvedLanguage]);

  return (
    <div className="home learn">
      <a className="skip-link" href="#learn-main">
        {t('learn.skip')}
      </a>
      <header className="home-header learn-header">
        <Link to="/" className="brand" aria-label={`${t('app.title')}: ${t('learn.homeLink')}`}>
          <svg className="brand-mark" viewBox="0 0 40 40" aria-hidden="true" focusable="false">
            <ellipse cx="20" cy="21" rx="17" ry="13" />
            <ellipse cx="19" cy="21" rx="11.5" ry="8.5" />
            <ellipse cx="18" cy="21" rx="6" ry="4.5" />
            <circle className="brand-ember" cx="17" cy="21" r="2.6" />
          </svg>
          <span className="wordmark">{t('app.title')}</span>
        </Link>
        <nav className="learn-nav" aria-label={t('learn.navLabel')}>
          <ul>
            {ORDER.map((key) => (
              <li key={key}>
                <Link to={PAGE_PATHS[key]} aria-current={key === page ? 'page' : undefined}>
                  {t(`learn.pages.${key}`)}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
        <div className="masthead-tools">
          <LanguageSelect />
          <ThemeButton />
        </div>
      </header>

      <main id="learn-main" className="home-main learn-main" tabIndex={-1}>
        <Suspense fallback={<p className="learn-loading">{t('learn.loading')}</p>}>
          <Page />
        </Suspense>

        <nav className="learn-onward" aria-label={t('learn.onwardLabel')}>
          {previous && (
            <Link to={PAGE_PATHS[previous]} className="learn-onward-link" rel="prev">
              <span className="learn-onward-kind">{t('learn.previous')}</span>
              <span className="learn-onward-title">{t(`learn.pages.${previous}`)}</span>
            </Link>
          )}
          {next && (
            <Link to={PAGE_PATHS[next]} className="learn-onward-link is-next" rel="next">
              <span className="learn-onward-kind">{t('learn.next')}</span>
              <span className="learn-onward-title">{t(`learn.pages.${next}`)}</span>
            </Link>
          )}
          <Link to="/map" className="button-primary learn-map">
            {t('learn.openMap')}
          </Link>
        </nav>
      </main>
    </div>
  );
}
