// SPDX-License-Identifier: GPL-3.0-or-later
import React from 'react';
import ReactDOM from 'react-dom/client';
import Root from './Root';
import { createApi } from './api/create';
import { MockApi } from './api/mock';
import './i18n';
// Leaflet's stylesheet comes before ours, as it always has, so our overrides win on equal
// specificity. It is in the entry although only the map needs it, because a lazy page's CSS
// would arrive after styles.css and reverse that order.
import 'leaflet/dist/leaflet.css';
import './tokens.css';
import './styles.css';

const api = createApi(
  import.meta.env.VITE_API_BASE_URL as string | undefined,
  window.location.origin,
);
ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <Root api={api} mock={api instanceof MockApi} />
  </React.StrictMode>,
);
