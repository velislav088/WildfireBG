// SPDX-License-Identifier: GPL-3.0-or-later
import { useTranslation } from 'react-i18next';

/** The language switch of every page. The choice is remembered by src/i18n. */
export default function LanguageSelect(): JSX.Element {
  const { t, i18n } = useTranslation();
  return (
    <div className="language-switcher">
      <label htmlFor="language" className="visually-hidden">
        {t('language.label')}
      </label>
      <select
        id="language"
        value={i18n.resolvedLanguage}
        onChange={(event) => {
          void i18n.changeLanguage(event.target.value);
        }}
      >
        <option value="en" lang="en">
          {t('language.en')}
        </option>
        <option value="bg" lang="bg">
          {t('language.bg')}
        </option>
      </select>
    </div>
  );
}
