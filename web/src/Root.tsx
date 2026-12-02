// SPDX-License-Identifier: GPL-3.0-or-later
// Chooses the page. Every page loads on demand, so the home page never loads Leaflet or the
// GeoTIFF decoder, the map never loads the home page, and neither loads the cluster page.
import { Suspense, lazy } from 'react';
import type { Api } from './api/types';
import { useRoute } from './router';

const App = lazy(() => import('./App'));
const Home = lazy(() => import('./home/Home'));
const Cluster = lazy(() => import('./cluster/Cluster'));

export default function Root({ api, mock }: { api: Api; mock: boolean }): JSX.Element {
  const route = useRoute();
  return (
    <Suspense fallback={null}>
      {route === 'map' ? (
        <App api={api} mock={mock} />
      ) : route === 'cluster' ? (
        <Cluster api={api} />
      ) : (
        <Home />
      )}
    </Suspense>
  );
}
