// SPDX-License-Identifier: GPL-3.0-or-later
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import common from './locales/en/common.json';
import bg from './locales/bg/common.json';

const storageKey = 'wildfirebg.language';
function initialLanguage(): string {
  try {
    const saved = localStorage.getItem(storageKey);
    if (saved === 'en' || saved === 'bg') return saved;
  } catch {
    // Storage may be disabled; browser preferences still work.
  }
  for (const language of navigator.languages) {
    const base = language.toLowerCase().split('-')[0];
    if (base === 'en' || base === 'bg') return base;
  }
  return 'en';
}

void i18n.use(initReactI18next).init({
  resources: { en: { translation: common }, bg: { translation: bg } },
  supportedLngs: ['en', 'bg'],
  lng: initialLanguage(),
  fallbackLng: 'en',
  interpolation: { escapeValue: false },
});
i18n.on('languageChanged', (language) => {
  try {
    localStorage.setItem(storageKey, language);
  } catch {
    // Language switching works even without persistent storage.
  }
});
export default i18n;
