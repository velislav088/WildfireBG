// SPDX-License-Identifier: GPL-3.0-or-later
const test = require('node:test');
const assert = require('node:assert/strict');

test('the marker reads theme colours once per theme, not once per frame', () => {
  let reads = 0;
  let theme = 'light';
  globalThis.Deck = {
    theme: () => theme,
    lib: { raster: { cssColor: () => { reads++; return [1, 2, 3, 255]; } } },
  };
  const mapview = require('../lib/mapview.js');
  const m = mapview.marker({ row: 1, col: 1 });
  m.alpha = 1;
  const ctx = new Proxy({}, { get: () => () => {}, set: () => true });
  const mv = { toPx: () => [0, 0] };
  for (let i = 0; i < 10; i++) m.layer(ctx, mv);
  const light = reads;
  theme = 'dark';
  m.layer(ctx, mv);
  assert.ok(light <= 2, `read ${light} colours in 10 frames`);
  assert.ok(reads > light, 'a theme change reads the colours again');
  globalThis.Deck = undefined;
});
