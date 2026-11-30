// SPDX-License-Identifier: GPL-3.0-or-later
// Chooses the page. Both pages load on demand, so the home page never loads Leaflet or the
// GeoTIFF decoder, and the map never loads the home page.
import { Suspense, lazy } from 'react';
import type { Api } from './api/types';
import { useRoute } from './router';

const App = lazy(() => import('./App'));
const Home = lazy(() => import('./home/Home'));

export default function Root({ api, mock }: { api: Api; mock: boolean }): JSX.Element {
  const route = useRoute();
  return (
    <Suspense fallback={null}>
      {route === 'map' ? <App api={api} mock={mock} /> : <Home />}
    </Suspense>
  );
}
