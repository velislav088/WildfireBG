// SPDX-License-Identifier: GPL-3.0-or-later
// The page for an address the app does not know (T-095). The server answers every path with
// index.html, so this page and not the home page is what a mistyped or old link shows. It is a
// lazy chunk of its own with its own text file (src/Root.tsx).
import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import i18n from '../i18n';
import en from '../i18n/locales/en/notFound.json';
import bg from '../i18n/locales/bg/notFound.json';
import { Link } from '../router';
import LanguageSelect from '../ui/LanguageSelect';
import ThemeButton from '../ui/ThemeButton';

i18n.addResourceBundle('en', 'translation', en, true, true);
i18n.addResourceBundle('bg', 'translation', bg, true, true);

export default function NotFound(): JSX.Element {
  const { t, i18n: instance } = useTranslation();

  useEffect(() => {
    document.title = `${t('app.title')}: ${t('notFound.title')}`;
    return () => {
      document.title = t('app.title');
    };
  }, [t, instance.resolvedLanguage]);

  return (
    <div className="home">
      <header className="home-header">
        <Link to="/" className="brand" aria-label={`${t('app.title')}: ${t('commands.home')}`}>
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

      <main className="home-main not-found">
        <h1 className="home-title">{t('notFound.title')}</h1>
        <p className="home-lede">{t('notFound.text')}</p>
        <div className="home-actions">
          <Link to="/" className="button-primary">
            {t('notFound.home')}
          </Link>
          <Link to="/map" className="not-found-map">
            {t('notFound.map')}
          </Link>
        </div>
      </main>
    </div>
  );
}
