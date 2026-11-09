// SPDX-License-Identifier: GPL-3.0-or-later
import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import { HttpApi } from './api/client';
import { MockApi } from './api/mock';
import './i18n';
import '@fontsource-variable/ibm-plex-sans/wdth.css';
import './styles.css';

const base = import.meta.env.VITE_API_BASE_URL as string | undefined;
const api = base ? new HttpApi(base) : new MockApi();
ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App api={api} mock={!base} />
  </React.StrictMode>,
);
