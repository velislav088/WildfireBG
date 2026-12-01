// SPDX-License-Identifier: GPL-3.0-or-later
// Theme choice: follow the system (the default), or force light or dark. The choice is kept in
// localStorage inside try/catch; the page works when storage is blocked. "System" removes the
// attribute, so the CSS follows prefers-color-scheme without any script. The same read happens
// in the inline script of index.html, before the first paint, so there is no flash.
import { useCallback, useState } from 'react';

export type ThemeChoice = 'system' | 'light' | 'dark';
export const THEME_KEY = 'wildfirebg.theme';
export const THEME_ORDER: readonly ThemeChoice[] = ['system', 'light', 'dark'];

export function readTheme(): ThemeChoice {
  try {
    const value = localStorage.getItem(THEME_KEY);
    return value === 'light' || value === 'dark' ? value : 'system';
  } catch {
    return 'system';
  }
}

export function applyTheme(choice: ThemeChoice): void {
  const root = document.documentElement;
  if (choice === 'system') delete root.dataset.theme;
  else root.dataset.theme = choice;
}

export function nextTheme(choice: ThemeChoice): ThemeChoice {
  return THEME_ORDER[(THEME_ORDER.indexOf(choice) + 1) % THEME_ORDER.length]!;
}

export function useTheme(): [ThemeChoice, (choice: ThemeChoice) => void] {
  const [choice, setChoice] = useState<ThemeChoice>(() => {
    const initial = readTheme();
    applyTheme(initial);
    return initial;
  });
  const set = useCallback((next: ThemeChoice) => {
    setChoice(next);
    applyTheme(next);
    try {
      if (next === 'system') localStorage.removeItem(THEME_KEY);
      else localStorage.setItem(THEME_KEY, next);
    } catch {
      // Storage blocked: the choice lasts until the page closes.
    }
  }, []);
  return [choice, set];
}
