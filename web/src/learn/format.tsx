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

/** "Source: docs/model/benchmarks.md", linked to the file on GitHub. */
export function Cite({ source }: { source: Source }): JSX.Element {
  const { t } = useTranslation();
  return (
    <p className="learn-source">
      {t('learn.source')}{' '}
      <a href={sourceUrl(source)} rel="noreferrer">
        {SOURCES[source]}
      </a>
    </p>
  );
}
