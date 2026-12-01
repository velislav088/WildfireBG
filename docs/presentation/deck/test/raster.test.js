// SPDX-License-Identifier: GPL-3.0-or-later
const test = require('node:test');
const assert = require('node:assert/strict');
const raster = require('../lib/raster.js');

test('viridis matches the app ramp', () => {
  assert.deepEqual(raster.viridis(0), [0, 0, 0, 0]);
  assert.deepEqual(raster.viridis(1), [253, 231, 37, 255]);
  assert.deepEqual(raster.viridis(0.5), [33, 145, 140, 255]);
  assert.deepEqual(raster.viridis(0.25), [59, 82, 139, 255]);
});

test('fire state follows arrival and burn steps', () => {
  assert.equal(raster.fireState(-1, 8, 100), 0);
  assert.equal(raster.fireState(10, 8, 9), 0);
  assert.equal(raster.fireState(10, 8, 10), 1);
  assert.equal(raster.fireState(10, 8, 17.9), 1);
  assert.equal(raster.fireState(10, 8, 18), 2);
});

test('css colours parse in both computed forms', () => {
  assert.deepEqual(raster.parseColor('rgb(1, 2, 3)'), [1, 2, 3, 255]);
  assert.deepEqual(raster.parseColor('rgba(10, 20, 30, 0.5)'), [10, 20, 30, 128]);
  assert.deepEqual(raster.parseColor('color(srgb 1 0.5 0 / 0.25)'), [255, 128, 0, 64]);
});
