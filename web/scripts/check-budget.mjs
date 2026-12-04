// SPDX-License-Identifier: GPL-3.0-or-later
// First-screen JavaScript budget (web/DESIGN.md):
//   npm run check:budget
// It measures the build that visitors get. The script builds the app itself as the deployment image
// does (deploy/Dockerfile.web: VITE_API_BASE_URL=/ npm run build), into node_modules/.budget-dist,
// so the default build (no API address, demo mode, a little smaller) is never measured by mistake.
// With `--dist <dir>` it measures an existing build instead, without building.
// There is one first screen per page (T-058, T-065, T-067). Each is the entry script and its static
// imports plus the page's own chunk and the chunks that chunk imports statically. Chunks that
// are loaded later (the GeoTIFF decoder, which the map imports on demand) are not counted.
// Sizes are gzip, level 9. Uses Vite's manifest (<dist>/.vite/manifest.json).
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { gzipSync } from 'node:zlib';

// 131 since 5 December 2026 (T-088, the relief on the map page): Kresna, the landscape the live API lists
// first, now opens as a relief, so the relief's own chunk, its colours and the switch are on the
// map's first screen; it measured 130.971 KiB. three.js itself stays lazy, as on the home page.
// 126 since 3 December 2026 (T-067), raised from 125 by the manager because the deployed build
// measured 125.0 KiB on main before T-067 (the earlier 125 limit was measured on the default build,
// about 0.5 KiB smaller); the maintainer will be told. 125 since T-035 (2 December 2026: the wind
// compass is rendered on the first screen and its chunk counts, FIRST_SCREEN_LAZY below), 122 since
// T-065 (the entry knows a third route), 120 before.
const BUDGET_KB = 131;
// Each page's chunk is found by its file name: Vite names a shared chunk by its first member.
const PAGES = {
  map: /^assets\/App-.*\.js$/,
  home: /^assets\/Home-.*\.js$/,
  cluster: /^assets\/Cluster-.*\.js$/,
  // The three reading pages (T-067) share one lazy frame, Learn, and each loads its own chunk.
  guide: /^assets\/Learn-.*\.js$/,
  how: /^assets\/Learn-.*\.js$/,
  method: /^assets\/Learn-.*\.js$/,
  // Kresna 2017 (T-088) is a fourth reading page in the same frame.
  kresna: /^assets\/Learn-.*\.js$/,
};
// Chunks that a page loads on demand but renders on its first screen, before any result exists.
// They are requested at once, so they count. WindControls (T-035) is the wind step's compass and
// presets in /map. Chunks that appear only with a result (the decoder, the time control) do not.
const FIRST_SCREEN_LAZY = {
  // MapRelief (T-088): the relief of Kresna, the landscape the live API lists first; three.js is
  // imported after it and is not counted, as on the home and Kresna pages.
  map: [/^assets\/WindControls-.*\.js$/, /^assets\/MapRelief-.*\.js$/],
  guide: [/^assets\/Guide-.*\.js$/],
  how: [/^assets\/HowItWorks-.*\.js$/],
  method: [/^assets\/Method-.*\.js$/],
  kresna: [/^assets\/Kresna-.*\.js$/],
};
const web = fileURLToPath(new URL('..', import.meta.url));
const given = process.argv.indexOf('--dist');
let distPath;
if (given > 0) {
  distPath = resolve(process.argv[given + 1]);
} else {
  distPath = resolve(web, 'node_modules/.budget-dist');
  execFileSync(
    process.execPath,
    [resolve(web, 'node_modules/vite/bin/vite.js'), 'build', '--outDir', distPath, '--emptyOutDir'],
    {
      cwd: web,
      stdio: ['ignore', 'ignore', 'inherit'],
      env: { ...process.env, VITE_API_BASE_URL: '/' },
    },
  );
}
console.log(`Measuring ${distPath}`);
const dist = pathToFileURL(`${distPath}/`);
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
  for (const lazy of FIRST_SCREEN_LAZY[page] ?? []) {
    const extra = chunkOf(lazy);
    if (!extra) throw new Error(`No chunk matches ${lazy} in the build.`);
    for (const key of closure(extra)) keys.add(key);
  }
  let total = 0;
  for (const key of keys) {
    const bytes = size(key);
    total += bytes;
    console.log(`  ${page}: ${manifest[key].file}: ${(bytes / 1024).toFixed(1)} KiB gzip`);
  }
  const kb = total / 1024;
  console.log(
    `First-screen JavaScript, ${page}: ${kb.toFixed(3)} KiB gzip (budget ${BUDGET_KB} KiB)`,
  );
  if (kb > BUDGET_KB) failed = true;
}
if (failed) {
  console.error('Over budget.');
  process.exit(1);
}
