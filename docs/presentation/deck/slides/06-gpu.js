// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 6, CPU first, then GPU (T-091). Two maps of the report's Kresna equivalence case (seed 11),
// one from each engine, fill side by side at the report's Kresna engine times (6.95 s and 1.26 s), so
// the motion never claims more than the report. Then the equality (15 / 15, difference 0), the planted
// error that the test catches, and the speed with the Kresna fit's engine time as two bars.
Deck.slide({
  id: 'gpu',
  builds: 4,
  mount(el, ctx) {
    const { lib, data, meta, copy } = ctx;
    const t = copy.text;
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="panel gpu-panel">
         <h1 class="title"></h1>
         <p class="lead g-lead"></p>
         <p class="body honest g-honest" data-beat="1"></p>
       </div>
       <div class="engines">
         <figure class="engine e-cpu"><div class="tile"></div><figcaption class="body"></figcaption></figure>
         <figure class="engine e-gpu"><div class="tile"></div><figcaption class="body"></figcaption></figure>
         <p class="caption g-case"></p>
       </div>
       <div class="gpu-facts">
         <div class="fact" data-only="1"><p class="hero number">${''}</p><p class="body f1"></p></div>
         <div class="fact" data-only="2"><p class="hero number error"></p><p class="body f2"></p></div>
         <div class="fact" data-only="3">
           <p class="hero number f3h"></p><p class="body f3"></p>
           <p class="caption f-fit"></p>
           <div class="bars">
             <span class="caption">${''}</span><span class="bar b-gpu"></span><span class="caption number v-gpu"></span>
             <span class="caption">${''}</span><span class="bar b-cpu"></span><span class="caption number v-cpu"></span>
           </div>
         </div>
       </div>`,
    );
    const q = (s) => el.querySelector(s);
    q('.title').textContent = copy.title;
    q('.g-lead').textContent = t.lead;
    q('.g-honest').textContent = t.honest;
    q('.e-cpu figcaption').textContent = t.cpu;
    q('.e-gpu figcaption').textContent = t.gpu;
    q('.g-case').textContent = t.case;
    const facts = el.querySelectorAll('.fact');
    facts[0].querySelector('.hero').textContent = t.b1hero;
    q('.f1').textContent = t.b1;
    facts[1].querySelector('.hero').textContent = t.b2hero;
    q('.f2').textContent = t.b2;
    q('.f3h').textContent = t.b3hero;
    q('.f3').textContent = t.b3;
    q('.f-fit').textContent = t.fit;
    const labels = q('.bars').querySelectorAll('span.caption:not(.number)');
    labels[0].textContent = t.fitGpu;
    labels[1].textContent = t.fitCpu;
    q('.v-gpu').textContent = t.s241;
    q('.v-cpu').textContent = t.s2172;

    const { rows, cols } = meta;
    const eq = meta.equivalence;
    // Each tile: the cached relief and the engine's probability, cropped to the burned area.
    const tiles = [
      [q('.e-cpu .tile'), data['equiv_cpu.u16']],
      [q('.e-gpu .tile'), data['equiv_gpu.u16']],
    ].map(([tile, counts]) => {
      const relief = document.createElement('canvas');
      relief.width = relief.height = lib.terrain.SIZE;
      const prob = lib.raster.layer(rows, cols);
      lib.raster.drawProbability(prob, counts, eq.size, 0.95);
      tile.append(relief, prob.canvas);
      return { tile, relief, prob: prob.canvas, counts };
    });
    const b = lib.mapview.bounds(data['equiv_cpu.u16']);
    const span = Math.max(b.r1 - b.r0, b.c1 - b.c0) + 24;
    const cx = (b.c0 + b.c1) / 2;
    const cy = (b.r0 + b.r1) / 2;
    const TILE = 460;
    const k = TILE / span;
    let reliefTheme = null;
    function paintRelief() {
      if (reliefTheme === Deck.theme()) return;
      for (const x of tiles) {
        const g = x.relief.getContext('2d');
        g.drawImage(lib.terrain.bitmap({}), 0, 0);
      }
      reliefTheme = Deck.theme();
    }
    for (const x of tiles) {
      for (const c of [x.relief, x.prob]) {
        c.style.width = `${cols}px`;
        c.style.height = `${rows}px`;
        c.style.transform = `translate(${TILE / 2 - cx * k}px, ${TILE / 2 - cy * k}px) scale(${k})`;
      }
    }
    // The fill: a circle from the ignition that grows to cover the burned area.
    const ign = eq.ignition;
    const R = Math.hypot(Math.max(ign.row - b.r0, b.r1 - ign.row), Math.max(ign.col - b.c0, b.c1 - ign.col)) + 2;
    const fill = [0, 0];
    function render() {
      paintRelief();
      tiles.forEach((x, i) => {
        x.prob.style.clipPath = `circle(${R * fill[i]}px at ${ign.col}px ${ign.row}px)`;
      });
    }

    const bars = [q('.b-gpu'), q('.b-cpu')];
    const SECONDS = [241, 2172]; // report section 6: engine time of the 1 512 runs
    function setBars(v) {
      bars.forEach((bar, i) => (bar.style.transform = `scaleX(${(SECONDS[i] / SECONDS[1]) * v})`));
    }

    function frame(build) {
      fill[0] = fill[1] = 1;
      setBars(build >= 3 ? 1 : 0);
      render();
    }

    return {
      show(build, { instant }) {
        Deck.beats(el, build);
        if (instant || (build !== 0 && build !== 3)) return frame(build);
        const a = lib.anim;
        if (build === 0) {
          fill[0] = fill[1] = 0;
          setBars(0);
          render();
          // The fill follows the report's engine times on the Kresna tile (section 4): 6.95 s on the
          // CPU, 1.26 s on the GPU, shown at 0.75 of real time.
          const CPU_MS = 6950 * 0.75;
          const RATIO = 6.95 / 1.26;
          a.tween({ ms: CPU_MS / RATIO, ease: a.ease.linear, onUpdate: (v) => { fill[1] = v; render(); } });
          a.tween({ ms: CPU_MS, ease: a.ease.linear, onUpdate: (v) => { fill[0] = v; render(); } });
        } else {
          frame(2);
          a.tween({ ms: 1400, ease: a.ease.out, onUpdate: setBars });
        }
      },
      leave() {},
      onTheme() {
        render();
      },
    };
  },
});
