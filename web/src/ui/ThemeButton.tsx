// SPDX-License-Identifier: GPL-3.0-or-later
// One button that steps through system, light and dark. One tab stop; the label names the
// current choice. The command menu offers the same choice by name.
import { useTranslation } from 'react-i18next';
import { nextTheme, useTheme, type ThemeChoice } from './theme';

function Icon({ choice }: { choice: ThemeChoice }): JSX.Element {
  return (
    <svg viewBox="0 0 16 16" aria-hidden="true" focusable="false">
      {choice === 'light' && (
        <>
          <circle cx="8" cy="8" r="3" />
          <path d="M8 1.5v1.6M8 12.9v1.6M1.5 8h1.6M12.9 8h1.6M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M3.4 12.6l1.1-1.1M11.5 4.5l1.1-1.1" />
        </>
      )}
      {choice === 'dark' && <path d="M13.2 9.6A5.6 5.6 0 0 1 6.4 2.8a5.6 5.6 0 1 0 6.8 6.8Z" />}
      {choice === 'system' && (
        <>
          <circle cx="8" cy="8" r="5.6" />
          <path d="M8 2.4a5.6 5.6 0 0 1 0 11.2Z" className="theme-fill" />
        </>
      )}
    </svg>
  );
}

export default function ThemeButton(): JSX.Element {
  const { t } = useTranslation();
  const [choice, setChoice] = useTheme();
  const label = t('theme.label', { value: t(`theme.${choice}`) });
  return (
    <button
      type="button"
      className="icon-button theme-button"
      aria-label={label}
      title={label}
      onClick={() => setChoice(nextTheme(choice))}
    >
      <Icon choice={choice} />
    </button>
  );
}
