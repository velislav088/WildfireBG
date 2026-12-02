// SPDX-License-Identifier: GPL-3.0-or-later
const test = require('node:test');
const assert = require('node:assert/strict');
const anim = require('../lib/anim.js');

test.afterEach(() => {
  anim.cancelAll();
  globalThis.Deck = undefined;
});

test('cancelAll stops every loop', () => {
  anim.loop(() => {});
  anim.loop(() => {});
  assert.equal(anim.active(), 2);
  anim.cancelAll();
  assert.equal(anim.active(), 0);
});

test('a loop ends when its function returns false', async () => {
  let calls = 0;
  anim.loop(() => ++calls < 3);
  await new Promise((r) => setTimeout(r, 200));
  assert.equal(calls, 3);
  assert.equal(anim.active(), 0);
});

test('reduced motion jumps to the end', async () => {
  let v;
  globalThis.Deck = { reduced: true };
  await anim.tween({ from: 0, to: 10, ms: 1000, onUpdate: (x) => { v = x; } });
  assert.equal(v, 10);
  assert.equal(anim.active(), 0);
});

test('a tween reaches its end value and resolves true', async () => {
  let v;
  const done = await anim.tween({ from: 0, to: 1, ms: 50, onUpdate: (x) => { v = x; } });
  assert.equal(done, true);
  assert.equal(v, 1);
});

test('a cancelled timeline stops before its next step', async () => {
  const seen = [];
  const t = anim.timeline([
    () => anim.wait(30).then((ok) => { seen.push('a'); return ok; }),
    () => { seen.push('b'); return Promise.resolve(true); },
  ]);
  anim.cancelAll();
  await t.done;
  assert.deepEqual(seen, ['a']);
});

test('cancelAll stops a timeline whose step waits on several tweens', async () => {
  const seen = [];
  const t = anim.timeline([
    () => Promise.all([anim.wait(50), anim.wait(50)]).then(() => true),
    () => { seen.push('b'); return Promise.resolve(true); },
  ]);
  anim.cancelAll();
  await t.done;
  assert.deepEqual(seen, []);
});
