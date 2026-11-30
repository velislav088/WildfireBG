// SPDX-License-Identifier: GPL-3.0-or-later
// Exports every slide of the motion deck (T-091) at its final build as a 1920 x 1080 PNG, light
// theme, with the slide's own text hidden: the background frames of the editable .pptx
// (build_pptx.py puts the text back as real PowerPoint text). Called by build_deck.py --frames.
//
//   node scripts/docs/frames_deck.mjs <deck.html> <out dir>
import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const require = createRequire(resolve(root, 'web/package.json'));
const { chromium } = require('playwright');

const [deck, out] = process.argv.slice(2).map((p) => resolve(p));
mkdirSync(out, { recursive: true });
const browser = await chromium.launch();
try {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, colorScheme: 'light' });
  await page.goto(`${pathToFileURL(deck).href}?print&frames`);
  await page.waitForFunction(() => window.Deck && window.Deck.isReady === true, null, { timeout: 60000 });
  await page.waitForTimeout(500);
  const ids = await page.evaluate(() => window.Deck.slides.map((s) => s.id));
  for (const [i, id] of ids.entries()) {
    const file = resolve(out, `${String(i).padStart(2, '0')}-${id}.png`);
    await page.locator(`.slide[data-id="${id}"]`).screenshot({ path: file });
  }
  console.log(`wrote ${ids.length} frames to ${out}`);
} finally {
  await browser.close();
}
