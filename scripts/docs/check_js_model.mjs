// SPDX-License-Identifier: GPL-3.0-or-later
// Checks the deck's browser copy of the model (docs/presentation/deck/lib/model.js) against the
// engine (T-091): the demo request with 20 members, seed 42, against dist-docs/deck-data/
// check20_counts.u16 from the CPU engine. Passes when the largest probability difference is at most
// 0.01, the project's CPU-GPU tolerance, and prints how many cells are identical.
//
//   node scripts/docs/check_js_model.mjs
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const require = createRequire(import.meta.url);
const model = require(resolve(root, 'docs/presentation/deck/lib/model.js'));
const dataDir = resolve(root, 'dist-docs/deck-data');
const read = (name, Type) => {
  const b = readFileSync(resolve(dataDir, name));
  return new Type(b.buffer, b.byteOffset, b.byteLength / Type.BYTES_PER_ELEMENT);
};

const meta = JSON.parse(readFileSync(resolve(dataDir, 'meta.json'), 'utf8'));
const land = {
  elevation: read('elevation.f32', Float32Array),
  fuel: read('fuel.u8', Uint8Array),
  rows: meta.rows,
  cols: meta.cols,
  cellSize: meta.cell_size_m,
};
const config = model.configFromMeta(meta.model);
const engine = read('check20_counts.u16', Uint16Array);
const N = 20;
const counts = new Uint16Array(engine.length);
const started = Date.now();
for (let k = 0; k < N; k++) {
  const arrival = model.runMember(land, config, {
    ignition: meta.ignition,
    wind: { speed: meta.wind.speed_ms, towardDeg: meta.wind.toward_deg },
    seed: meta.demo.seed,
    member: k,
    maxSteps: meta.demo.max_steps,
  });
  for (let i = 0; i < arrival.length; i++) if (arrival[i] >= 0) counts[i]++;
}
let maxDiff = 0;
let identical = 0;
for (let i = 0; i < counts.length; i++) {
  const d = Math.abs(counts[i] - engine[i]) / N;
  if (d > maxDiff) maxDiff = d;
  if (counts[i] === engine[i]) identical++;
}
const ms = Date.now() - started;
const ok = maxDiff <= 0.01;
console.log(`${ok ? 'PASS' : 'FAIL'} browser model against the engine: ${N} members, max |p difference| ${maxDiff}, ` +
  `${identical} of ${counts.length} cells identical, ${(ms / N).toFixed(0)} ms per member`);
process.exit(ok ? 0 : 1);
