// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 2, one fire is not an answer (T-091): member 0 spreads; member 1 spreads from the same
// point and takes another shape; 48 real members fill the slide as small multiples; they fly into
// the map and become the probability of the demo run (500 members) in viridis, with the legend, and
// a probe reads one real cell of that run: its count out of 500 and the probability it gives.
Deck.slide({
  id: 'ensemble',
  builds: 4,
  mount(el, ctx) {
    const { lib, data, meta, copy } = ctx;
    const t = copy.text;
    const kit = lib.kit;
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="k-glass ens-col">
         <p class="k-eyebrow e-kick"></p>
         <h1 class="title"></h1>
         <div class="ens-counter">
           ${kit.icon('dice', true)}
           <div><p class="k-big number e-n">1</p><p class="k-name e-nl"></p></div>
         </div>
         <div class="ens-steps"></div>
         <div class="ens-legend" data-beat="3">
           <div class="legend"><span class="l-rare"></span><span class="bar"></span><span class="l-always"></span></div>
           <p class="caption l-never"></p>
         </div>
         <p class="body honest l-note" data-beat="3"></p>
       </div>
       <div class="ens-probe" data-beat="3"><span class="dot"></span><div class="k-card is-flow"><p class="k-kicker number pr-v"></p><p class="k-name pr-l"></p></div></div>
       <p class="caption ens-thumbs map-note" data-only="2"></p>`,
    );
    const q = (s) => el.querySelector(s);
    q('.e-kick').textContent = t.kicker;
    q('.title').textContent = copy.title;
    q('.e-nl').textContent = t.nLabel;
    for (const k of ['never', 'note', 'rare', 'always']) q(`.l-${k}`).textContent = t[k];
    q('.ens-thumbs').textContent = t.thumbs;
    q('.legend .bar').style.background = lib.raster.legendGradient();
    const stepsOl = kit.steps(q('.ens-steps'), [
      { title: t.s1, text: t.one },
      { title: t.s2, text: t.two },
      { title: t.s3, text: t.many },
      { title: t.s4, text: t.count },
    ], { column: true });
    const counter = q('.e-n');
    const setN = (v) => (counter.textContent = lib.format.bg(Math.round(v)));

    const m0 = data['member_0.i16'];
    const m1 = data['member_1.i16'];
    const counts = data['demo_counts.u16'];
    const N = meta.demo.size;
    const both = lib.mapview.bounds(counts);
    const framed = lib.mapview.fit(both, { x: 72, y: 72, w: 1000, h: 936 }, 16);
    const mv = lib.mapview.create(el, framed);
    const f0 = lib.mapview.fire(m0);
    const f1 = lib.mapview.fire(m1);
    const mark = lib.mapview.marker(meta.ignition);
    mark.alpha = 1;

    // The probe: a real cell of the demo run burned in 350 of 500 members (or the nearest count),
    // the one closest to the ignition, so it sits inside the picture.
    const { rows, cols } = meta;
    let probe = null;
    for (const want of [350, 349, 351, 348, 352, 345, 355]) {
      let best = Infinity;
      for (let i = 0; i < counts.length; i++) {
        if (counts[i] !== want) continue;
        const r = (i / cols) | 0;
        const c = i % cols;
        const d = Math.hypot(r - meta.ignition.row - 70, c - meta.ignition.col + 110);
        if (d < best) { best = d; probe = { r, c, n: want }; }
      }
      if (probe) break;
    }
    if (probe) {
      q('.pr-v').textContent = `${probe.n} / ${N} = ${lib.format.bg(probe.n / N, 2)}`;
      q('.pr-l').textContent = t.probe;
    }

    // Member 0 left as an outline (ghost) once member 1 burns.
    const ghostLayer = lib.raster.layer(rows, cols);
    const probLayer = lib.raster.layer(rows, cols);
    let ghostTheme = null;
    const ghost = { alpha: 0 };
    function paintGhost() {
      if (ghostTheme === Deck.theme()) return;
      const mask = new Uint8Array(m0.length);
      for (let i = 0; i < m0.length; i++) mask[i] = m0[i] >= 0 ? 1 : 0;
      const ink = lib.raster.cssColor('--ink');
      lib.raster.drawMask(ghostLayer, mask, [ink[0], ink[1], ink[2], 90]);
      ghostTheme = Deck.theme();
    }
    lib.raster.drawProbability(probLayer, counts, N, 0.92);

    // Small multiples: 48 members, cropped to the area the ensemble reaches.
    const TH = meta.thumbs;
    const thumbsData = data['thumbs.u8'];
    const f = TH.size / cols;
    const crop = { x: both.c0 * f, y: both.r0 * f, w: (both.c1 - both.c0) * f, h: (both.r1 - both.r0) * f };
    const grid = { cols: 8, rows: 6, x: 72, y: 150, w: 1000, h: 820, gap: 14 };
    const cell = Math.min((grid.w - (grid.cols - 1) * grid.gap) / grid.cols, (grid.h - (grid.rows - 1) * grid.gap) / grid.rows);
    const thumbCanvases = [];
    let thumbsTheme = null;
    function paintThumbs() {
      if (thumbsTheme === Deck.theme()) return;
      const ink = lib.raster.cssColor('--ink');
      thumbCanvases.length = 0;
      for (let k = 0; k < TH.n; k++) {
        const l = lib.raster.layer(TH.size, TH.size);
        lib.raster.drawMask(l, thumbsData.subarray(k * TH.size * TH.size, (k + 1) * TH.size * TH.size), [...ink.slice(0, 3), 230]);
        thumbCanvases.push(l.canvas);
      }
      thumbsTheme = Deck.theme();
    }
    const thumbs = { show: 0, fly: 0, alpha: 0 };
    const prob = { alpha: 0 };

    function thumbRect(k) {
      const c = k % grid.cols;
      const r = (k / grid.cols) | 0;
      const ratio = crop.h / crop.w;
      const w = cell;
      const h = Math.min(cell, cell * ratio);
      return { x: grid.x + c * (cell + grid.gap), y: grid.y + r * (cell + grid.gap) + (cell - h) / 2, w, h };
    }

    const probeEl = q('.ens-probe');
    const paper = () => lib.raster.cssColor('--surface');
    mv.layers = [
      () => {
        if (ghost.alpha > 0) {
          paintGhost();
          mv.drawGrid(ghostLayer.canvas, { alpha: ghost.alpha, smooth: false });
        }
      },
      (c2, v) => (f1.t > 0 ? f1.layer(c2, v) : f0.layer(c2, v)),
      () => {
        if (prob.alpha > 0) mv.drawGrid(probLayer.canvas, { alpha: prob.alpha, smooth: false });
      },
      mark.layer,
      (c2, v) => {
        if (probe) {
          const [x, y] = v.toPx(probe.r + 0.5, probe.c + 0.5);
          probeEl.style.left = `${Math.round(x)}px`;
          probeEl.style.top = `${Math.round(y)}px`;
        }
        if (thumbs.alpha <= 0 || thumbs.show <= 0) return;
        paintThumbs();
        const [x0, y0] = v.toPx(both.r0, both.c0);
        const [x1, y1] = v.toPx(both.r1, both.c1);
        const target = { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
        const [pr, pg, pb] = paper();
        const shown = Math.min(TH.n, Math.ceil(thumbs.show));
        for (let k = 0; k < shown; k++) {
          const a = Math.min(1, thumbs.show - k) * thumbs.alpha;
          const from = thumbRect(k);
          // Each thumb leaves with a small delay, so they pour into the map one after another.
          const kk = Math.min(1, Math.max(0, thumbs.fly * 1.6 - (k / TH.n) * 0.6));
          const e = lib.anim.ease.inOut(kk);
          const r = {
            x: from.x + (target.x - from.x) * e,
            y: from.y + (target.y - from.y) * e,
            w: from.w + (target.w - from.w) * e,
            h: from.h + (target.h - from.h) * e,
          };
          c2.save();
          c2.globalAlpha = a * (1 - kk) + a * kk * 0.08;
          if (kk < 0.5) {
            c2.fillStyle = `rgb(${pr} ${pg} ${pb})`;
            c2.beginPath();
            c2.roundRect(r.x - 4, r.y - 4, r.w + 8, r.h + 8, 10 * (1 - kk));
            c2.fill();
          }
          c2.imageSmoothingEnabled = false;
          c2.drawImage(thumbCanvases[k], crop.x, crop.y, crop.w, crop.h, r.x, r.y, r.w, r.h);
          c2.restore();
        }
      },
    ];

    const COUNT = [1, 2, TH.n, N];
    function frame(build) {
      f0.t = f0.end;
      f1.t = build >= 1 ? f1.end : 0;
      ghost.alpha = build >= 1 && build < 3 ? 1 : 0;
      thumbs.show = build === 2 ? TH.n : 0;
      thumbs.alpha = build === 2 ? 1 : 0;
      thumbs.fly = 0;
      prob.alpha = build >= 3 ? 1 : 0;
      if (build >= 3) {
        f0.t = 0;
        f1.t = 0;
      }
      kit.setSteps(stepsOl, build);
      setN(COUNT[build]);
      mv.draw();
    }

    return {
      show(build, { instant }) {
        Deck.beats(el, build);
        if (instant) return frame(build);
        const a = lib.anim;
        if (build === 0) {
          frame(0);
          f0.t = 0;
          f0.run(mv, 80);
        } else if (build === 1) {
          frame(0);
          kit.setSteps(stepsOl, 1);
          setN(2);
          ghost.alpha = 0;
          a.timeline([
            () => a.tween({ ms: 500, onUpdate: (k) => { ghost.alpha = k; f0.t = f0.end; mv.draw(); } }),
            () => { f1.t = 0.01; return f1.run(mv, 80); },
          ]);
        } else if (build === 2) {
          frame(1);
          kit.setSteps(stepsOl, 2);
          thumbs.alpha = 1;
          a.tween({ from: 0, to: TH.n, ms: 1600, ease: a.ease.linear, onUpdate: (v) => { thumbs.show = v; setN(Math.max(2, v)); mv.draw(); } });
        } else {
          frame(2);
          kit.setSteps(stepsOl, 3);
          a.tween({ from: TH.n, to: N, ms: 1500, ease: a.ease.out, onUpdate: setN });
          a.timeline([
            () => a.tween({ ms: 1500, ease: a.ease.linear, onUpdate: (k) => {
              thumbs.fly = k;
              prob.alpha = Math.max(0, (k - 0.35) / 0.65);
              f0.t = k < 0.5 ? f0.end : 0;
              f1.t = k < 0.5 ? f1.end : 0;
              ghost.alpha = Math.max(0, 1 - k * 2);
              mv.draw();
            } }),
            () => { frame(3); return Promise.resolve(true); },
          ]);
        }
      },
      leave() {},
      onTheme() {
        mv.draw();
      },
    };
  },
});
