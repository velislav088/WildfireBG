// SPDX-License-Identifier: GPL-3.0-or-later
// A small router: the home page at "/", the map app at "/map", the cluster page at "/cluster" and
// reading pages: "/guide", "/how-it-works" and "/method" (T-067), and "/kresna" (T-088). No dependency: the history
// API is enough. Any other path is the not-found page (T-095); a static server still answers
// it with HTTP 200, since every path serves index.html.
import { useSyncExternalStore, type AnchorHTMLAttributes, type MouseEvent } from 'react';

export type Route = 'home' | 'map' | 'cluster' | 'guide' | 'how' | 'method' | 'kresna' | 'notFound';

const ROUTES: Record<string, Route> = {
  '': 'home',
  '/index.html': 'home',
  '/map': 'map',
  '/cluster': 'cluster',
  '/guide': 'guide',
  '/how-it-works': 'how',
  '/method': 'method',
  '/kresna': 'kresna',
};

export function routeOf(pathname: string): Route {
  return ROUTES[pathname.replace(/\/+$/, '')] ?? 'notFound';
}

const NAVIGATE = 'wildfirebg:navigate';

function subscribe(onChange: () => void): () => void {
  window.addEventListener('popstate', onChange);
  window.addEventListener(NAVIGATE, onChange);
  return () => {
    window.removeEventListener('popstate', onChange);
    window.removeEventListener(NAVIGATE, onChange);
  };
}

export function useRoute(): Route {
  return routeOf(useSyncExternalStore(subscribe, () => window.location.pathname));
}

export function navigate(to: string): void {
  if (window.location.pathname === to) return;
  window.history.pushState(null, '', to);
  window.dispatchEvent(new Event(NAVIGATE));
  window.scrollTo?.(0, 0);
}

/** An ordinary link that changes page without a reload. Modified clicks keep their meaning. */
export function Link({
  to,
  onClick,
  ...rest
}: { to: string } & Omit<AnchorHTMLAttributes<HTMLAnchorElement>, 'href'>): JSX.Element {
  const handle = (event: MouseEvent<HTMLAnchorElement>): void => {
    onClick?.(event);
    if (
      event.defaultPrevented ||
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey ||
      rest.target === '_blank'
    )
      return;
    event.preventDefault();
    navigate(to);
  };
  return <a {...rest} href={to} onClick={handle} />;
}
