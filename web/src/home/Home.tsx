// SPDX-License-Identifier: GPL-3.0-or-later
// The home page (T-058): what the project is, in under a minute, then the map. Nothing here
// loads Leaflet, map tiles or the GeoTIFF decoder; the map is a separate page (src/Root.tsx).
import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import i18n from '../i18n';
import en from '../i18n/locales/en/home.json';
import bg from '../i18n/locales/bg/home.json';
import { legendGradient } from '../map/colorRamp';
import { Link } from '../router';
import LanguageSelect from '../ui/LanguageSelect';
import ThemeButton from '../ui/ThemeButton';
import figure from '../assets/home-result.png';
import { FACTS, FIGURE_IGNITION, LINKS } from './content';

// The home page's text is its own file, loaded with the page and not with the first screen.
i18n.addResourceBundle('en', 'translation', en, true, true);
i18n.addResourceBundle('bg', 'translation', bg, true, true);

export default function Home(): JSX.Element {
  const { t, i18n: instance } = useTranslation();
  const format = (value: number, digits = 0): string =>
    new Intl.NumberFormat(instance.resolvedLanguage, {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    }).format(value);

  useEffect(() => {
    document.title = `${t('app.title')}: ${t('home.title')}`;
    return () => {
      document.title = t('app.title');
    };
  }, [t, instance.resolvedLanguage]);

  const steps = ['choose', 'wind', 'read'] as const;
  return (
    <div className="home">
      <header className="home-header">
        <div className="brand">
          <svg className="brand-mark" viewBox="0 0 40 40" aria-hidden="true" focusable="false">
            <ellipse cx="20" cy="21" rx="17" ry="13" />
            <ellipse cx="19" cy="21" rx="11.5" ry="8.5" />
            <ellipse cx="18" cy="21" rx="6" ry="4.5" />
            <circle className="brand-ember" cx="17" cy="21" r="2.6" />
          </svg>
          <span className="wordmark">{t('app.title')}</span>
        </div>
        <div className="masthead-tools">
          <LanguageSelect />
          <ThemeButton />
        </div>
      </header>

      <main className="home-main">
        <section className="home-hero" aria-labelledby="home-title">
          <div className="home-hero-text">
            <h1 id="home-title" className="home-title">
              {t('home.title')}
            </h1>
            <p className="home-lede">{t('home.lede')}</p>
            <div className="home-actions">
              <Link to="/map" className="button-primary">
                {t('home.open')}
              </Link>
              <p className="home-disclaimer">{t('home.disclaimer')}</p>
            </div>
          </div>
          <figure className="home-figure">
            <div className="home-figure-frame">
              <img
                src={figure}
                alt={t('home.figure.alt')}
                width={312}
                height={305}
                decoding="async"
              />
              <span
                className="home-ignition"
                role="img"
                aria-label={t('home.figure.ignition')}
                style={{ left: `${FIGURE_IGNITION.x * 100}%`, top: `${FIGURE_IGNITION.y * 100}%` }}
              />
            </div>
            <div className="home-legend" role="img" aria-label={t('home.figure.legend')}>
              <span className="legend" style={{ background: legendGradient }} />
              <span className="legend-ticks">
                <span>{format(0)}%</span>
                <span>{format(100)}%</span>
              </span>
            </div>
            <figcaption>
              {t('home.figure.caption', {
                members: format(FACTS.members),
                speed: format(FACTS.figureWindSpeed),
                direction: format(FACTS.figureWindToward),
              })}
            </figcaption>
          </figure>
        </section>

        <section className="home-section" aria-labelledby="home-how">
          <h2 id="home-how">{t('home.how.title')}</h2>
          <ol className="home-steps">
            {steps.map((step) => (
              <li key={step} className="home-step">
                <h3>{t(`home.how.${step}.title`)}</h3>
                <p>{t(`home.how.${step}.text`)}</p>
              </li>
            ))}
          </ol>
        </section>

        <section className="home-section home-prose" aria-labelledby="home-gpu">
          <h2 id="home-gpu">{t('home.gpu.title')}</h2>
          <p>{t('home.gpu.text', { members: format(FACTS.members) })}</p>
          <p>
            {t('home.gpu.speed', {
              low: format(FACTS.speedupLow, 1),
              high: format(FACTS.speedupHigh, 1),
            })}
          </p>
          <p>
            {t('home.gpu.check', {
              runs: format(FACTS.equivalenceRuns),
              difference: format(FACTS.equivalenceDifference),
            })}
          </p>
        </section>

        <section className="home-section home-prose" aria-labelledby="home-trust">
          <h2 id="home-trust">{t('home.trust.title')}</h2>
          <p>
            {t('home.trust.text', {
              low: format(FACTS.predictedLowHa),
              high: format(FACTS.predictedHighHa),
              observed: format(FACTS.observedHa),
              primary: format(FACTS.overlapPrimary, 2),
              best: format(FACTS.overlapBest, 2),
            })}
          </p>
          <p className="home-verdict">{t('home.trust.verdict')}</p>
        </section>

        <nav className="home-section" aria-labelledby="home-links">
          <h2 id="home-links">{t('home.links.title')}</h2>
          <ul className="home-links">
            {(
              [
                ['guide', '/guide'],
                ['how', '/how-it-works'],
                ['method', '/method'],
                ['cluster', '/cluster'],
              ] as const
            ).map(([key, to]) => (
              <li key={key}>
                <Link to={to}>{t(`home.links.${key}`)}</Link>
              </li>
            ))}
            {(['source', 'report', 'api', 'data', 'licence'] as const).map((key) => (
              <li key={key}>
                <a href={LINKS[key]} rel="noreferrer">
                  {t(`home.links.${key}`)}
                </a>
              </li>
            ))}
          </ul>
        </nav>
      </main>
    </div>
  );
}
