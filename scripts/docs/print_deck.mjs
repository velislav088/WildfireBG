// SPDX-License-Identifier: GPL-3.0-or-later
// Prints the motion deck (T-091) to PDF: every slide at its final build, one 1920 x 1080 page each,
// in the light theme (paper and print). Called by build_deck.py --pdf.
//
//   node scripts/docs/print_deck.mjs <deck.html> <deck.pdf>
import { createRequire } from 'node:module';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const require = createRequire(resolve(root, 'web/package.json'));
const { chromium } = require('playwright');

const [deck, out] = process.argv.slice(2).map((p) => resolve(p));
const browser = await chromium.launch();
try {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, colorScheme: 'light' });
  await page.goto(`${pathToFileURL(deck).href}?print`);
  await page.waitForFunction(() => window.Deck && window.Deck.isReady === true, null, { timeout: 60000 });
  await page.waitForTimeout(500);
  await page.pdf({ path: out, width: '1920px', height: '1080px', printBackground: true, pageRanges: '' });
  console.log(`wrote ${out}`);
} finally {
  await browser.close();
}
