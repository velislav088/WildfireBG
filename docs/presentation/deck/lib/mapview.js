// SPDX-License-Identifier: GPL-3.0-or-later
// A full-bleed map on a slide (T-091): the shared terrain plus the slide's own layers, under a view
// (centre and zoom in grid cells) that can move. Layers are functions (ctx, view) drawn in order.
// Colours come from the theme at draw time; onTheme() redraws.
(function (root) {
  'use strict';

  const W = 1920;
  const H = 1080;
  const BASE = H / 512; // pixels per cell at zoom 1: the grid fills the stage's height

  function create(el, opts = {}) {
    const D = root.Deck;
    // Grid layers are canvas elements placed by a CSS transform: the compositor scales and blends
    // them on the GPU. Vector marks (markers, outlines, thumbnails) go on one overlay canvas on top.
    const map = document.createElement('div');
    map.className = 'map';
    el.prepend(map);
    const canvas = document.createElement('canvas');
    canvas.className = 'layer';
    canvas.width = W;
    canvas.height = H;
    map.appendChild(canvas);
    const ctx = canvas.getContext('2d');

    // The map's own copies of the cached relief, so two slides never fight over one element.
    const relief = [0, 1].map(() => {
      const c = document.createElement('canvas');
      c.width = c.height = D.lib.terrain.SIZE;
      return { canvas: c, key: null };
    });
    function showRelief(slot, light) {
      const r = relief[slot];
      const key = `${D.theme()}|${light.azimuthDeg}|${light.altitudeDeg}|${light.exaggeration}`;
      if (r.key !== key) {
        const g = r.canvas.getContext('2d');
        g.clearRect(0, 0, r.canvas.width, r.canvas.height);
        g.drawImage(D.lib.terrain.bitmap(light), 0, 0);
        r.key = key;
      }
      return r.canvas;
    }

    let claimed = [];
    const mv = {
      canvas,
      ctx,
      map,
      view: { cx: 256, cy: 256, zoom: 1, ...(opts.view || {}) },
      focus: { x: W / 2, y: H / 2, ...(opts.focus || {}) },
      light: { azimuthDeg: 315, altitudeDeg: 40, exaggeration: 1.6, ...(opts.light || {}) },
      terrainAlpha: opts.terrainAlpha ?? 1,
      layers: [],

      scale() {
        return this.view.zoom * BASE;
      },
      toPx(r, c) {
        const s = this.scale();
        return [this.focus.x + (c - this.view.cx) * s, this.focus.y + (r - this.view.cy) * s];
      },
      // Shows a grid-sized canvas (rows x cols cells, any pixel size) on the map, in call order.
      drawGrid(source, { smooth = true, alpha = 1, composite = 'source-over' } = {}) {
        const s = this.scale();
        const [x, y] = this.toPx(0, 0);
        if (!source.classList.contains('grid')) source.classList.add('grid');
        const st = source.style;
        st.width = `${D.meta.cols}px`;
        st.height = `${D.meta.rows}px`;
        st.transform = `translate(${x}px, ${y}px) scale(${s})`;
        st.opacity = String(alpha);
        st.mixBlendMode = composite === 'lighter' ? 'plus-lighter' : 'normal';
        st.imageRendering = smooth ? 'auto' : 'pixelated';
        st.visibility = 'visible';
        claimed.push(source);
      },
      // Keeps the grid covering the whole stage, so its edge never shows.
      clamp() {
        const { rows, cols } = D.meta;
        const cover = Math.max(W / (cols * BASE), H / (rows * BASE));
        const v = this.view;
        if (v.zoom < cover) v.zoom = cover;
        const s = this.scale();
        v.cx = Math.min(Math.max(v.cx, this.focus.x / s), cols - (W - this.focus.x) / s);
        v.cy = Math.min(Math.max(v.cy, this.focus.y / s), rows - (H - this.focus.y) / s);
      },
      draw() {
        if (opts.cover !== false) this.clamp();
        const before = claimed;
        claimed = [];
        ctx.clearRect(0, 0, W, H);
        if (this.terrainAlpha > 0) {
          // A light between two cached angles is a cross-fade of the two.
          const T = D.lib.terrain;
          const az = this.light.azimuthDeg;
          const a0 = Math.floor(az / T.STEP_DEG) * T.STEP_DEG;
          const k = (az - a0) / T.STEP_DEG;
          this.drawGrid(showRelief(0, { ...this.light, azimuthDeg: a0 }), { alpha: this.terrainAlpha });
          if (k > 0.001) {
            this.drawGrid(showRelief(1, { ...this.light, azimuthDeg: a0 + T.STEP_DEG }), { alpha: this.terrainAlpha * k });
          }
        }
        for (const layer of this.layers) layer(ctx, this);
        for (const c of before) if (!claimed.includes(c)) c.style.visibility = 'hidden';
        // Keep the DOM in the order the layers drew, under the overlay.
        let node = map.firstChild;
        for (const c of claimed) {
          if (node !== c) map.insertBefore(c, node);
          else node = node.nextSibling;
          if (node === c) node = c.nextSibling;
        }
        if (map.lastChild !== canvas) map.appendChild(canvas);
      },
      // Moves the view (and, if given, the focus point) over ms; resolves false if cancelled.
      moveTo(view, ms = 1400, focus = null) {
        const from = { ...this.view };
        const to = { ...from, ...view };
        const f0 = { ...this.focus };
        const f1 = { ...f0, ...(focus || {}) };
        return D.lib.anim.tween({
          ms,
          ease: D.lib.anim.ease.inOut,
          onUpdate: (k) => {
            // Zoom moves geometrically so the motion feels even.
            this.view = {
              cx: from.cx + (to.cx - from.cx) * k,
              cy: from.cy + (to.cy - from.cy) * k,
              zoom: from.zoom * Math.pow(to.zoom / from.zoom, k),
            };
            this.focus = { x: f0.x + (f1.x - f0.x) * k, y: f0.y + (f1.y - f0.y) * k };
            this.draw();
          },
        });
      },
    };
    return mv;
  }

  // Fire colours of the current theme, read once per theme.
  let cache = { theme: null };
  function fireColours() {
    const D = root.Deck;
    const theme = D.theme();
    if (cache.theme !== theme) {
      const c = D.lib.raster.cssColor;
      cache = { theme, colours: { front: c('--deck-front'), ember: c('--ember'), char: c('--deck-char') } };
    }
    return cache.colours;
  }

  // burn_steps per fuel code, from meta.json.
  function burnSteps() {
    const steps = [];
    for (const [code, f] of Object.entries(root.Deck.meta.fuel)) steps[Number(code)] = f.burn_steps;
    return steps;
  }

  // The largest arrival step of a raster, for the end of a spread animation.
  function lastArrival(arrival) {
    let m = 0;
    for (const a of arrival) if (a > m) m = a;
    return m;
  }

  // Grid bounds of the cells with 0 < value (arrival rasters: 0 <= value), up to maxValue.
  function bounds(grid, maxValue = Infinity) {
    const { rows, cols } = root.Deck.meta;
    let r0 = rows;
    let r1 = -1;
    let c0 = cols;
    let c1 = -1;
    for (let i = 0; i < grid.length; i++) {
      if (grid[i] < 0 || grid[i] > maxValue || (grid[i] === 0 && !(grid instanceof Int16Array))) continue;
      const r = (i / cols) | 0;
      const c = i % cols;
      if (r < r0) r0 = r;
      if (r > r1) r1 = r;
      if (c < c0) c0 = c;
      if (c > c1) c1 = c;
    }
    return { r0, r1: r1 + 1, c0, c1: c1 + 1 };
  }

  // A view that shows bounds inside a stage area {x, y, w, h}, with padding in cells.
  function fit(b, area, pad = 12) {
    const rows = b.r1 - b.r0 + 2 * pad;
    const cols = b.c1 - b.c0 + 2 * pad;
    const zoom = Math.min(area.w / (cols * BASE), area.h / (rows * BASE));
    return {
      view: { cx: (b.c0 + b.c1) / 2, cy: (b.r0 + b.r1) / 2, zoom },
      focus: { x: area.x + area.w / 2, y: area.y + area.h / 2 },
    };
  }

  // A spreading fire from an arrival raster; set .t (steps) and draw it as a layer.
  function fire(arrival) {
    const D = root.Deck;
    const { rows, cols } = D.meta;
    const l = D.lib.raster.layer(rows, cols);
    const glow = document.createElement('canvas'); // a cheap blur: the fire shrunk, then scaled up
    glow.width = cols / 4;
    glow.height = rows / 4;
    const gctx = glow.getContext('2d');
    const steps = burnSteps();
    const fuel = D.data['fuel.u8'];
    const f = {
      t: 0,
      end: lastArrival(arrival) + Math.max(...steps.filter(Number.isFinite)) + 1,
      drawn: null,
      layer: (ctx, mv) => {
        if (f.t <= 0) return;
        const key = `${D.theme()}|${f.t}`;
        if (f.drawn !== key) {
          D.lib.raster.drawFire(l, arrival, fuel, steps, f.t, fireColours());
          f.drawn = key;
        }
        mv.drawGrid(l.canvas, { smooth: true });
        if (f.t < f.end) {
          if (f.glowKey !== key) {
            gctx.clearRect(0, 0, glow.width, glow.height);
            gctx.imageSmoothingQuality = 'high';
            gctx.drawImage(l.canvas, 0, 0, glow.width, glow.height);
            f.glowKey = key;
          }
          mv.drawGrid(glow, { smooth: true, composite: 'lighter', alpha: 0.45 });
        }
      },
      // Runs t from its current value to the end at stepsPerSecond, redrawing mv.
      run(mv, stepsPerSecond = 60, to = f.end) {
        const from = f.t;
        return D.lib.anim.tween({
          from,
          to,
          ms: ((to - from) / stepsPerSecond) * 1000,
          ease: D.lib.anim.ease.linear,
          onUpdate: (t) => {
            f.t = t;
            mv.draw();
          },
        });
      },
    };
    return f;
  }

  // The app's ignition marker: an ember dot in a light ring, with an optional pulse.
  function marker(cell) {
    const D = root.Deck;
    let colours = { theme: null };
    const m = {
      alpha: 0,
      scale: 1,
      pulse: 0,
      layer: (ctx, mv) => {
        if (m.alpha <= 0) return;
        const [x, y] = mv.toPx(cell.row + 0.5, cell.col + 0.5);
        if (colours.theme !== D.theme()) {
          colours = { theme: D.theme(), ember: D.lib.raster.cssColor('--ember'), ring: D.lib.raster.cssColor('--marker-ring') };
        }
        const { ember, ring } = colours;
        ctx.save();
        ctx.globalAlpha = m.alpha;
        if (m.pulse > 0 && m.pulse < 1) {
          ctx.strokeStyle = `rgb(${ember[0]} ${ember[1]} ${ember[2]} / ${1 - m.pulse})`;
          ctx.lineWidth = 4;
          ctx.beginPath();
          ctx.arc(x, y, 14 + 60 * m.pulse, 0, Math.PI * 2);
          ctx.stroke();
        }
        ctx.fillStyle = `rgb(${ring[0]} ${ring[1]} ${ring[2]})`;
        ctx.beginPath();
        ctx.arc(x, y, 16 * m.scale, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = `rgb(${ember[0]} ${ember[1]} ${ember[2]})`;
        ctx.beginPath();
        ctx.arc(x, y, 11 * m.scale, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      },
      // Drops the marker in and sends one pulse; redraws mv.
      async drop(mv) {
        const a = D.lib.anim;
        const ok = await a.tween({
          ms: 520,
          onUpdate: (k) => {
            m.alpha = k;
            m.scale = 2.2 - 1.2 * k;
            mv.draw();
          },
        });
        if (!ok) return false;
        return a.tween({ ms: 900, ease: a.ease.out, onUpdate: (k) => { m.pulse = k; mv.draw(); } });
      },
    };
    return m;
  }

  const mapview = { create, fireColours, burnSteps, lastArrival, bounds, fit, fire, marker, W, H, BASE };
  root.Deck = root.Deck || {};
  root.Deck.lib = root.Deck.lib || {};
  root.Deck.lib.mapview = mapview;
  if (typeof module !== 'undefined') module.exports = mapview;
})(globalThis);
