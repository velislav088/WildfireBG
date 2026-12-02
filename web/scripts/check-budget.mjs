// SPDX-License-Identifier: GPL-3.0-or-later
// First-screen JavaScript budget (web/DESIGN.md). Run after `npm run build`:
//   npm run check:budget
// There are three first screens, one per page (T-058, T-065). Each is the entry script and its static
// imports plus the page's own chunk and the chunks that chunk imports statically. Chunks that
// are loaded later (the GeoTIFF decoder, which the map imports on demand) are not counted.
// Sizes are gzip, level 9. Uses Vite's manifest (dist/.vite/manifest.json).
import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';

// 122 since T-065 (was 120): the entry now knows a third route, which cost the map 0.4 KiB.
const BUDGET_KB = 122;
// Each page's chunk is found by its file name: Vite names a shared chunk by its first member.
const PAGES = {
  map: /^assets\/App-.*\.js$/,
  home: /^assets\/Home-.*\.js$/,
  cluster: /^assets\/Cluster-.*\.js$/,
};
const dist = new URL('../dist/', import.meta.url);
const manifest = JSON.parse(readFileSync(new URL('.vite/manifest.json', dist), 'utf8'));

function closure(key, seen = new Set()) {
  if (seen.has(key)) return seen;
  seen.add(key);
  for (const next of manifest[key]?.imports ?? []) closure(next, seen);
  return seen;
}
const entry = Object.keys(manifest).find((key) => manifest[key].isEntry);
const chunkOf = (pattern) => Object.keys(manifest).find((key) => pattern.test(manifest[key].file));
if (!entry) throw new Error('No entry in the Vite manifest.');

const size = (key) =>
  gzipSync(readFileSync(new URL(manifest[key].file, dist)), { level: 9 }).length;

let failed = false;
for (const [page, pattern] of Object.entries(PAGES)) {
  const source = chunkOf(pattern);
  if (!source) throw new Error(`No chunk matches ${pattern} in the build.`);
  const keys = new Set([...closure(entry), ...closure(source)]);
  let total = 0;
  for (const key of keys) {
    const bytes = size(key);
    total += bytes;
    console.log(`  ${page}: ${manifest[key].file}: ${(bytes / 1024).toFixed(1)} KiB gzip`);
  }
  const kb = total / 1024;
  console.log(
    `First-screen JavaScript, ${page}: ${kb.toFixed(1)} KiB gzip (budget ${BUDGET_KB} KiB)`,
  );
  if (kb > BUDGET_KB) failed = true;
}
if (failed) {
  console.error('Over budget.');
  process.exit(1);
}
