// SPDX-License-Identifier: GPL-3.0-or-later
// First-screen JavaScript budget (web/DESIGN.md). Run after `npm run build`:
//   npm run check:budget
// It reads dist/index.html, follows the entry script and its static imports (modulepreload),
// and compares their gzip size with the budget. Lazily loaded chunks (the GeoTIFF decoder)
// are not part of the first screen.
import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';

const BUDGET_KB = 120;
const dist = new URL('../dist/', import.meta.url);
const html = readFileSync(new URL('index.html', dist), 'utf8');
const files = [
  ...html.matchAll(/<script[^>]+src="\/([^"]+\.js)"/g),
  ...html.matchAll(/<link[^>]+rel="modulepreload"[^>]+href="\/([^"]+\.js)"/g),
].map((match) => match[1]);
let total = 0;
for (const file of new Set(files)) {
  const size = gzipSync(readFileSync(new URL(file, dist)), { level: 9 }).length;
  total += size;
  console.log(`${file}: ${(size / 1024).toFixed(1)} KiB gzip`);
}
const kb = total / 1024;
console.log(`First-screen JavaScript: ${kb.toFixed(1)} KiB gzip (budget ${BUDGET_KB} KiB)`);
if (kb > BUDGET_KB) {
  console.error('Over budget.');
  process.exit(1);
}
