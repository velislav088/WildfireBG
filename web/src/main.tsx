// SPDX-License-Identifier: GPL-3.0-or-later
import React from 'react';
import ReactDOM from 'react-dom/client';
import Root from './Root';
import { HttpApi, resolveApiBase } from './api/client';
import { MockApi } from './api/mock';
import './i18n';
// Leaflet's stylesheet comes before ours, as it always has, so our overrides win on equal
// specificity. It is in the entry although only the map needs it, because a lazy page's CSS
// would arrive after styles.css and reverse that order.
import 'leaflet/dist/leaflet.css';
import './tokens.css';
import './styles.css';

const base = import.meta.env.VITE_API_BASE_URL as string | undefined;
const api = base ? new HttpApi(resolveApiBase(base, window.location.origin)) : new MockApi();
ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <Root api={api} mock={!base} />
  </React.StrictMode>,
);
