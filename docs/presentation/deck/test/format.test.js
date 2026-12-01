// SPDX-License-Identifier: GPL-3.0-or-later
const test = require('node:test');
const assert = require('node:assert/strict');
const format = require('../lib/format.js');

test('bulgarian number format', () => {
  assert.equal(format.bg(2175), '2 175');
  assert.equal(format.bg(0.7, 2), '0,70');
  assert.equal(format.bg(2175.6, 1), '2 175,6');
  assert.equal(format.bg(500), '500');
  assert.equal(format.range(9.8, 13.4, 1), '9,8–13,4');
});
