// SPDX-License-Identifier: GPL-3.0-or-later
import '@testing-library/jest-dom/vitest';
import { cleanup } from '@testing-library/react';
import { afterEach } from 'vitest';

// jsdom does not implement scrolling; the router scrolls to the top on a page change.
window.scrollTo = () => {};

afterEach(() => {
  cleanup();
  // The landscape list is cached for stale-while-revalidate; tests start without it.
  localStorage.clear();
});
