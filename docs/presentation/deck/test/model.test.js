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

// A BigInt reference of model.hpp's counter-based draws.
const M = (1n << 64n) - 1n;
const GAMMA = 0x9E3779B97F4A7C15n;
const mix64Ref = (z) => {
  z = ((z ^ (z >> 30n)) * 0xBF58476D1CE4E5B9n) & M;
  z = ((z ^ (z >> 27n)) * 0x94D049BB133111EBn) & M;
  return z ^ (z >> 31n);
};
const deriveRef = (s, k) => mix64Ref((s + (k + 1n) * GAMMA) & M);
const uniformRef = (seed, counter) => Number(mix64Ref(seed ^ mix64Ref((counter + 1n) & M)) >> 11n) * 2 ** -53;
const pair = (b) => [Number(b >> 32n), Number(b & 0xffffffffn)];
const big = ([h, l]) => (BigInt(h) << 32n) | BigInt(l);

test('mix64 matches the BigInt reference', () => {
  let x = 0x0123456789abcdefn;
  for (let i = 0; i < 1000; i++) {
    x = mix64Ref(x + BigInt(i));
    assert.equal(big(model.mix64Pair(...pair(x))), mix64Ref(x));
  }
});

test('member seeds and draws match the reference', () => {
  for (const [s, k] of [[42n, 0n], [42n, 7n], [11n, 499n], [M, 3n]]) {
    const seed = model.deriveSeed(s, Number(k));
    assert.equal(big(seed), deriveRef(s, k));
    for (const c of [0, 1, 8 * 262144 * 400 + 7, 123456789]) {
      assert.equal(model.counterUniform(seed, c), uniformRef(deriveRef(s, k), BigInt(c)));
    }
  }
});
