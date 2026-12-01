// SPDX-License-Identifier: GPL-3.0-or-later
// Raster drawing for the motion deck (T-091): the baked grids into canvases. A layer is an
// offscreen canvas of grid size; slides scale it onto their own canvas. Colours are read from the
// app's CSS tokens at draw time, so a theme change redraws in the new theme.
(function (root) {
  'use strict';

  // The stops of web/src/map/colorRamp.ts: viridis, shared with the app's overlay and legend.
  const STOPS = [
    [68, 1, 84],
    [59, 82, 139],
    [33, 145, 140],
    [94, 201, 98],
    [253, 231, 37],
  ];

  function viridis(p) {
    if (!(p > 0)) return [0, 0, 0, 0];
    const position = Math.min(1, p) * (STOPS.length - 1);
    const index = Math.min(Math.floor(position), STOPS.length - 2);
    const f = position - index;
    const c = STOPS[index].map((v, i) => Math.round(v + (STOPS[index + 1][i] - v) * f));
    return [c[0], c[1], c[2], 255];
  }

  const LUT = (() => {
    const lut = new Uint8ClampedArray(1001 * 4);
    for (let i = 0; i <= 1000; i++) lut.set(viridis(i / 1000), i * 4);
    return lut;
  })();

  const legendGradient = () =>
    `linear-gradient(to right, ${STOPS.map((s, i) => `rgb(${s.join(' ')}) ${(i / (STOPS.length - 1)) * 100}%`).join(', ')})`;

  // 0 not burning (yet), 1 burning, 2 burned, at time t (in steps, fractional).
  function fireState(arrival, burnSteps, t) {
    if (arrival < 0 || t < arrival) return 0;
    return t < arrival + burnSteps ? 1 : 2;
  }

  function parseColor(text) {
    let m = /^rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,\s/]+([\d.]+%?))?\s*\)$/.exec(text.trim());
    if (m) {
      const a = m[4] === undefined ? 1 : m[4].endsWith('%') ? parseFloat(m[4]) / 100 : Number(m[4]);
      return [Number(m[1]), Number(m[2]), Number(m[3]), Math.round(a * 255)];
    }
    m = /^color\(srgb\s+([\d.e-]+)\s+([\d.e-]+)\s+([\d.e-]+)(?:\s*\/\s*([\d.]+%?))?\s*\)$/.exec(text.trim());
    if (m) {
      const a = m[4] === undefined ? 1 : m[4].endsWith('%') ? parseFloat(m[4]) / 100 : Number(m[4]);
      return [m[1], m[2], m[3]].map((v) => Math.round(Number(v) * 255)).concat(Math.round(a * 255));
    }
    return [0, 0, 0, 255];
  }

  let probe = null;
  // The computed colour of a CSS custom property (e.g. '--ember') in the current theme.
  function cssColor(name) {
    if (!probe) {
      probe = document.createElement('span');
      probe.setAttribute('aria-hidden', 'true');
      probe.style.cssText = 'position:absolute;width:0;height:0;overflow:hidden;visibility:hidden;pointer-events:none';
      document.body.appendChild(probe);
    }
    probe.style.color = `var(${name})`;
    return parseColor(getComputedStyle(probe).color);
  }

  function decode(name) {
    return root.Deck.data[name];
  }

  function layer(rows, cols) {
    const canvas = document.createElement('canvas');
    canvas.width = cols;
    canvas.height = rows;
    const ctx = canvas.getContext('2d');
    return { canvas, ctx, image: ctx.createImageData(cols, rows), rows, cols };
  }

  function clear(l) {
    l.image.data.fill(0);
  }

  function flush(l) {
    l.ctx.putImageData(l.image, 0, 0);
    return l.canvas;
  }

  // Fire at time t: burning cells glow from the front colour to ember as they age; burned is char.
  function drawFire(l, arrival, fuel, burnSteps, t, colours) {
    const d = l.image.data;
    const { front, ember, char } = colours;
    for (let i = 0; i < arrival.length; i++) {
      const a = arrival[i];
      const o = i * 4;
      if (a < 0 || t < a) {
        d[o + 3] = 0;
        continue;
      }
      const steps = burnSteps[fuel[i]] || 1;
      const age = t - a;
      if (age < steps) {
        const k = age / steps;
        d[o] = front[0] + (ember[0] - front[0]) * k;
        d[o + 1] = front[1] + (ember[1] - front[1]) * k;
        d[o + 2] = front[2] + (ember[2] - front[2]) * k;
        d[o + 3] = 255;
      } else {
        d[o] = char[0];
        d[o + 1] = char[1];
        d[o + 2] = char[2];
        d[o + 3] = char[3];
      }
    }
    return flush(l);
  }

  function drawProbability(l, counts, n, alpha = 1) {
    const d = l.image.data;
    for (let i = 0; i < counts.length; i++) {
      const o = i * 4;
      const c = counts[i];
      if (!c) {
        d[o + 3] = 0;
        continue;
      }
      const k = Math.round((c / n) * 1000) * 4;
      d[o] = LUT[k];
      d[o + 1] = LUT[k + 1];
      d[o + 2] = LUT[k + 2];
      d[o + 3] = 255 * alpha;
    }
    return flush(l);
  }

  function drawMask(l, mask, colour) {
    const d = l.image.data;
    for (let i = 0; i < mask.length; i++) {
      const o = i * 4;
      if (mask[i]) d.set(colour, o);
      else d[o + 3] = 0;
    }
    return flush(l);
  }

  // Rings in grid coordinates (row, col) drawn with a cell -> pixel transform.
  function traceRings(ctx, rings, { scale = 1, x = 0, y = 0 } = {}) {
    ctx.beginPath();
    for (const ring of rings) {
      ring.forEach(([r, c], i) => (i ? ctx.lineTo(x + c * scale, y + r * scale) : ctx.moveTo(x + c * scale, y + r * scale)));
      ctx.closePath();
    }
  }

  const raster = {
    STOPS, viridis, legendGradient, fireState, parseColor, cssColor, decode, layer, clear,
    drawFire, drawProbability, drawMask, traceRings,
  };
  root.Deck = root.Deck || {};
  root.Deck.lib = root.Deck.lib || {};
  root.Deck.lib.raster = raster;
  if (typeof module !== 'undefined') module.exports = raster;
})(globalThis);
