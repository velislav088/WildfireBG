// SPDX-License-Identifier: GPL-3.0-or-later
// Chooses the page. Every page loads on demand, so the home page never loads Leaflet or the
// GeoTIFF decoder, the map never loads the home page, and neither loads the cluster page or the
// four reading pages (guide, how it works, method, Kresna 2017), which share one lazy frame (src/learn/).
import { Suspense, lazy } from 'react';
import type { Api } from './api/types';
import { useRoute } from './router';

const App = lazy(() => import('./App'));
const Home = lazy(() => import('./home/Home'));
const Cluster = lazy(() => import('./cluster/Cluster'));
const Learn = lazy(() => import('./learn/Learn'));
const NotFound = lazy(() => import('./home/NotFound'));

export default function Root({ api, mock }: { api: Api; mock: boolean }): JSX.Element {
  const route = useRoute();
  return (
    <Suspense fallback={null}>
      {route === 'map' ? (
        <App api={api} mock={mock} />
      ) : route === 'cluster' ? (
        <Cluster api={api} />
      ) : route === 'home' ? (
        <Home />
      ) : route === 'notFound' ? (
        <NotFound />
      ) : (
        <Learn page={route} />
      )}
    </Suspense>
  );
}
