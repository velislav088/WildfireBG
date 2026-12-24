// SPDX-License-Identifier: GPL-3.0-or-later
// Small helpers shared by the three reading pages: numbers in the page's language and a link to
// the repository file a number comes from.
import { useTranslation } from 'react-i18next';
import { SOURCES, sourceUrl, type Source } from './facts';

/** Formats a number for the current language with exactly `digits` decimals (1,234.5 / 1 234,5). */
export function useNumber(): (value: number, digits?: number) => string {
  const { i18n } = useTranslation();
  const language = i18n.resolvedLanguage ?? 'en';
  return (value, digits = 0) =>
    new Intl.NumberFormat(language, {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    }).format(value);
}

/** Writes an ISO date as "24 December 2026" in the current language. */
export function useLongDate(): (iso: string) => string {
  const { i18n } = useTranslation();
  const language = i18n.resolvedLanguage ?? 'en';
  return (iso) =>
    new Intl.DateTimeFormat(language === 'en' ? 'en-GB' : language, {
      day: 'numeric',
      month: 'long',
      year: 'numeric',
      timeZone: 'UTC',
    }).format(new Date(iso));
}

/** "Source: docs/model/benchmarks.md", linked to the file on GitHub; one or more files. */
export function Cite({ source }: { source: Source | Source[] }): JSX.Element {
  const { t } = useTranslation();
  const sources = Array.isArray(source) ? source : [source];
  return (
    <p className="learn-source">
      {t('learn.source')}
      {sources.map((item, index) => (
        <span key={item}>
          {index > 0 ? ', ' : ' '}
          <a href={sourceUrl(item)} rel="noreferrer">
            {SOURCES[item]}
          </a>
        </span>
      ))}
    </p>
  );
}
