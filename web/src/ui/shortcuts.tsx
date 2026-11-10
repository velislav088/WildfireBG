// SPDX-License-Identifier: GPL-3.0-or-later
// Keyboard shortcuts. "Mod" is Command on Apple platforms and Control elsewhere.

export const isApple = (): boolean =>
  /mac|iphone|ipad|ipod/i.test(
    (navigator as Navigator & { userAgentData?: { platform?: string } }).userAgentData?.platform ??
      navigator.platform ??
      '',
  );

/** Keys shown to people, e.g. ["Ctrl", "K"] or ["⌘", "K"]. */
export function shortcutKeys(key: string): string[] {
  return [isApple() ? '⌘' : 'Ctrl', key];
}

/** The aria-keyshortcuts value, e.g. "Control+K" or "Meta+K". */
export function ariaShortcut(key: string): string {
  return `${isApple() ? 'Meta' : 'Control'}+${key}`;
}

export function isMod(event: KeyboardEvent | React.KeyboardEvent): boolean {
  return isApple() ? event.metaKey && !event.ctrlKey : event.ctrlKey && !event.metaKey;
}

export function Keys({ keys }: { keys: string[] }): JSX.Element {
  return (
    <span className="keys" aria-hidden="true">
      {keys.map((key) => (
        <kbd key={key}>{key}</kbd>
      ))}
    </span>
  );
}
