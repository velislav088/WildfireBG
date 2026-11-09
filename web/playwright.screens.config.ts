// SPDX-License-Identifier: GPL-3.0-or-later
// Screenshot capture for the redesign record (T-041). Not part of CI: run it by hand with
//   SHOTS_PREFIX=after npx playwright test -c playwright.screens.config.ts
// It reuses the e2e mock API and build, and writes PNGs to docs/demo/screenshots/$SHOTS_DIR (default redesign-v2).
import { defineConfig } from '@playwright/test';
import base from './playwright.config';

export default defineConfig({
  ...base,
  testDir: 'e2e/screens',
  testMatch: '**/*.screens.ts',
  fullyParallel: false,
  workers: 1,
  reporter: 'list',
});
