// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 7, Kresna 2017 told honestly (T-091): the demo run (also the primary 2017 run: Mechkul,
// 6 m/s toward 225 degrees) in viridis over the relief; the observed scar over it; the gap between
// the assumed ignition and the scar ("about 1 km", as the report says, not a measured figure);
// three Jaccard bars with their meaning, and the verdict.
Deck.slide({
  id: 'kresna',
  builds: 4,
  mount(el, ctx) {
    const { lib, data, meta, copy } = ctx;
    const t = copy.text;
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="kresna-col">
         <p class="k-eyebrow k-kick"></p>
         <h1 class="title"></h1>
         <p class="k-text k-lead"></p>
         <div class="k-card is-flow kr-legend">
           <div class="legend"><span class="l-rare"></span><span class="bar"></span><span class="l-always"></span></div>
           <div class="kr-scar" data-beat="1"><span class="swatch"></span><span class="caption k-scar"></span></div>
         </div>
         <div class="k-card is-flow jaccard" data-beat="3">
           <p class="k-name k-j"></p>
           ${[0, 1, 2].map((i) => `<div class="jrow r${i}"><span class="k-text j${i}"></span><span class="jbar"><span></span></span><span class="k-kicker number v${i}"></span></div>`).join('')}
           <div class="jscale"><span>0</span><span>0,5</span><span>1</span></div>
         </div>
         <div class="k-card is-flow kr-verdict" data-beat="3">
           ${lib.kit.icon('warn', true)}
           <div><p class="k-kicker honest k-verdict"></p><p class="k-text k-area"></p></div>
         </div>
       </div>
       <div class="gap-label map-note" data-beat="2"><p class="lead k-gap"></p><p class="caption k-gapnote"></p></div>`,
    );
    const q = (s) => el.querySelector(s);
    const ens = Deck.copy.slides.find((s) => s.id === 'ensemble').text;
    q('.k-kick').textContent = t.kicker;
    q('.title').textContent = copy.title;
    q('.k-lead').textContent = t.lead;
    q('.l-rare').textContent = ens.rare;
    q('.l-always').textContent = ens.always;
    q('.legend .bar').style.background = lib.raster.legendGradient();
    q('.k-scar').textContent = t.scar;
    q('.k-j').textContent = t.jaccard;
    for (const i of [0, 1, 2]) {
      q(`.j${i}`).textContent = t[`j${i}`];
      q(`.v${i}`).textContent = t[`v${i}`];
    }
    q('.k-area').textContent = t.area;
    q('.k-verdict').textContent = t.verdict;
    q('.k-gap').textContent = t.gap;
    q('.k-gapnote').textContent = t.gapNote;
    const VALUES = [0, 0.11, 0.23].map((v, i) => Number(t[`v${i}`].replace(',', '.')) || v);

    const { rows, cols } = meta;
    const counts = data['demo_counts.u16'];
    const rings = meta.scar.rings;
    const pb = lib.mapview.bounds(counts);
    const all = { r0: pb.r0, r1: pb.r1, c0: pb.c0, c1: pb.c1 };
    for (const ring of rings) for (const [r, c] of ring) {
      all.r0 = Math.min(all.r0, r); all.r1 = Math.max(all.r1, r); all.c0 = Math.min(all.c0, c); all.c1 = Math.max(all.c1, c);
    }
    // The burned area and the scar together span the whole tile, so the whole tile is shown on the
    // left, not stretched to cover the stage: the two must be seen side by side.
    const framed = lib.mapview.fit(all, { x: 24, y: 24, w: 1032, h: 1032 }, 4);
    el.classList.add('k-slide');
    const mv = lib.mapview.create(el, { ...framed, cover: false });
    const prob = lib.raster.layer(rows, cols);
    lib.raster.drawProbability(prob, counts, meta.demo.size, 0.9);
    const mark = lib.mapview.marker(meta.ignition);
    mark.alpha = 1;

    // The scar point nearest the ignition, for the gap bracket.
    const ig = [meta.ignition.row + 0.5, meta.ignition.col + 0.5];
    let near = null;
    let best = Infinity;
    for (const ring of rings) for (const [r, c] of ring) {
      const d = Math.hypot(r - ig[0], c - ig[1]);
      if (d < best) { best = d; near = [r, c]; }
    }

    const S = { prob: 0, scar: 0, fill: 0, gap: 0 };
    let pattern = null;
    let patternTheme = null;
    function hatch(c2) {
      if (patternTheme !== Deck.theme()) {
        const tile = document.createElement('canvas');
        tile.width = tile.height = 14;
        const g = tile.getContext('2d');
        const [r, gg, b] = lib.raster.cssColor('--deck-scar');
        g.strokeStyle = `rgb(${r} ${gg} ${b} / 0.5)`;
        g.lineWidth = 2.5;
        g.beginPath();
        g.moveTo(-2, 16); g.lineTo(16, -2); g.moveTo(-2, 2); g.lineTo(2, -2); g.moveTo(12, 16); g.lineTo(16, 12);
        g.stroke();
        pattern = c2.createPattern(tile, 'repeat');
        patternTheme = Deck.theme();
      }
      return pattern;
    }
    mv.layers = [
      () => {
        if (S.prob > 0) mv.drawGrid(prob.canvas, { alpha: S.prob, smooth: false });
      },
      (c2, v) => {
        if (S.scar <= 0) return;
        const s = v.scale();
        const [x, y] = v.toPx(0, 0);
        lib.raster.traceRings(c2, rings, { scale: s, x, y });
        if (S.fill > 0) {
          c2.save();
          c2.globalAlpha = S.fill;
          c2.fillStyle = hatch(c2);
          c2.fill('evenodd');
          c2.restore();
        }
        const [r, g, b] = lib.raster.cssColor('--deck-scar');
        c2.save();
        c2.strokeStyle = `rgb(${r} ${g} ${b})`;
        c2.lineWidth = 3.5;
        c2.lineJoin = 'round';
        if (S.scar < 1) c2.setLineDash([40000 * S.scar, 40000]);
        c2.stroke();
        c2.restore();
      },
      mark.layer,
      (c2, v) => {
        if (S.gap <= 0) return;
        const [x0, y0] = v.toPx(ig[0], ig[1]);
        const [x1, y1] = v.toPx(near[0], near[1]);
        const xe = x0 + (x1 - x0) * S.gap;
        const ye = y0 + (y1 - y0) * S.gap;
        const [r, g, b] = lib.raster.cssColor('--ink');
        c2.save();
        c2.strokeStyle = `rgb(${r} ${g} ${b})`;
        c2.lineWidth = 4;
        c2.setLineDash([12, 10]);
        c2.beginPath();
        c2.moveTo(x0, y0);
        c2.lineTo(xe, ye);
        c2.stroke();
        c2.setLineDash([]);
        c2.beginPath();
        c2.arc(xe, ye, 8, 0, Math.PI * 2);
        c2.fillStyle = `rgb(${r} ${g} ${b})`;
        c2.fill();
        c2.restore();
        // The label sits beside the bracket's middle.
        const label = q('.gap-label');
        label.style.left = `${Math.round(Math.min(x0, x1) - 470)}px`;
        label.style.top = `${Math.round(y0 - 150)}px`;
      },
    ];

    const bars = Array.from(el.querySelectorAll('.jbar span'));
    function setBars(k) {
      bars.forEach((b, i) => (b.style.transform = `scaleX(${VALUES[i] * k})`));
    }

    function frame(build) {
      S.prob = 1;
      S.scar = build >= 1 ? 1 : 0;
      S.fill = build >= 1 ? 1 : 0;
      S.gap = build >= 2 ? 1 : 0;
      setBars(build >= 3 ? 1 : 0);
      mv.draw();
    }

    return {
      show(build, { instant }) {
        Deck.beats(el, build);
        if (instant) return frame(build);
        const a = lib.anim;
        if (build === 0) {
          frame(0);
          S.prob = 0;
          a.tween({ ms: 1200, onUpdate: (k) => { S.prob = k; mv.draw(); } });
        } else if (build === 1) {
          frame(0);
          a.timeline([
            () => a.tween({ ms: 2000, ease: a.ease.inOut, onUpdate: (k) => { S.scar = k; mv.draw(); } }),
            () => a.tween({ ms: 600, onUpdate: (k) => { S.fill = k; mv.draw(); } }),
          ]);
        } else if (build === 2) {
          frame(1);
          a.tween({ ms: 1200, ease: a.ease.inOut, onUpdate: (k) => { S.gap = k; mv.draw(); } });
        } else {
          frame(2);
          a.tween({ ms: 1400, ease: a.ease.out, onUpdate: setBars });
        }
      },
      leave() {},
      onTheme() {
        mv.draw();
      },
    };
  },
});
