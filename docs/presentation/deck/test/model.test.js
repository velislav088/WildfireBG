// SPDX-License-Identifier: GPL-3.0-or-later
const test = require('node:test');
const assert = require('node:assert/strict');
const model = require('../lib/model.js');

const grass = { base: 0.45, moisture: 0.3, speed: 0, towardDeg: 0, n: 0, tanS: 0, cap: 0.95 };

test('grass on flat ground in calm air', () => {
  assert.ok(Math.abs(model.ignitionP(grass) - 0.135) < 1e-12);
});

test('a 6 m/s wind straight toward the neighbour', () => {
  const p = model.ignitionP({ ...grass, speed: 6, towardDeg: 0, n: 0 });
  assert.ok(Math.abs(p - 0.135 * Math.exp(0.42)) < 1e-12);
  assert.equal(p.toFixed(2), '0.21');
});

test('a diagonal neighbour uses the normalised direction', () => {
  // NE (n = 1) with the wind toward 45 degrees: cos theta = 1
  const p = model.ignitionP({ ...grass, speed: 6, towardDeg: 45, n: 1 });
  assert.ok(Math.abs(p - 0.135 * Math.exp(0.42)) < 1e-12);
  // NE with the wind toward north: cos theta = 1/sqrt(2)
  const q = model.ignitionP({ ...grass, speed: 6, towardDeg: 0, n: 1 });
  assert.ok(Math.abs(q - 0.135 * Math.exp(0.42 / Math.SQRT2)) < 1e-12);
});

test('uphill raises the odds and the cap holds', () => {
  assert.ok(model.ignitionP({ ...grass, tanS: 0.3 }) > 0.135);
  assert.equal(model.ignitionP({ ...grass, base: 10 }), 0.95);
});
