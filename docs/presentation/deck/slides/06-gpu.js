// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 6, CPU first, then GPU (T-091). Two maps of the report's Kresna equivalence case (seed 11),
// one from each engine, fill side by side at the report's Kresna engine times (6.95 s and 1.26 s),
// each with a clock that counts those seconds, so the motion never claims more than the report.
// Then the equality (15 / 15, difference 0), the planted error that the test catches, and the speed
// with the Kresna fit's engine time as two bars; each fact stays, the current one is outlined.
Deck.slide({
  id: 'gpu',
  builds: 4,
  mount(el, ctx) {
    const { lib, data, meta, copy } = ctx;
    const t = copy.text;
    const kit = lib.kit;
    el.classList.add('k-slide');
    kit.head(el, { eyebrow: t.kicker, title: copy.title, lead: t.lead, cls: 'gpu-head' });
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="gpu-engines">
         ${['cpu', 'gpu'].map((k) => `<figure class="k-card is-flow gpu-engine e-${k}">
            <div class="ge-top">${kit.icon(k, k === 'gpu')}<div><p class="k-kicker"></p><p class="k-name"></p></div></div>
            <div class="tile"></div>
            <div class="ge-clock"><span class="k-mono number clock">0,00 с</span><span class="ge-done">${kit.icon('check')}</span></div>
          </figure>`).join('')}
         <div class="gpu-eq" data-beat="1"><b>=</b><span class="caption g-eq"></span></div>
       </div>
       <p class="caption g-case"></p>
       <div class="gpu-facts">
         <div class="k-card is-flow fact f-1" data-beat="1">
           <p class="k-big number fh1"></p><p class="k-text fb1"></p><p class="k-name honest-note g-honest"></p>
         </div>
         <div class="k-card is-flow fact f-2" data-beat="2">
           <p class="k-big number error fh2"></p><p class="k-text fb2"></p>
         </div>
         <div class="k-card is-flow fact f-3" data-beat="3">
           <div class="f3-top"><p class="k-big number fh3"></p><p class="k-text fb3"></p></div>
           <p class="k-name f-fit"></p>
           <div class="bars">
             <span class="caption l-gpu"></span><span class="k-bar"><span class="b-gpu"></span></span><span class="caption number v-gpu"></span>
             <span class="caption l-cpu"></span><span class="k-bar is-muted"><span class="b-cpu"></span></span><span class="caption number v-cpu"></span>
           </div>
         </div>
       </div>`,
    );
    const q = (s) => el.querySelector(s);
    q('.e-cpu .k-kicker').textContent = t.cpu;
    q('.e-cpu .k-name').textContent = t.cpuSub;
    q('.e-gpu .k-kicker').textContent = t.gpu;
    q('.e-gpu .k-name').textContent = t.gpuSub;
    q('.g-eq').textContent = t.eq;
    q('.g-case').textContent = t.case;
    q('.fh1').textContent = t.b1hero;
    q('.fb1').textContent = t.b1;
    q('.g-honest').textContent = t.honest;
    q('.fh2').textContent = t.b2hero;
    q('.fb2').textContent = t.b2;
    q('.fh3').textContent = t.b3hero;
    q('.fb3').textContent = t.b3;
    q('.f-fit').textContent = t.fit;
    q('.l-gpu').textContent = t.fitGpu;
    q('.l-cpu').textContent = t.fitCpu;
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
    const TILE = 420;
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
    const SEC = [6.95, 1.26]; // report section 4: the Kresna tile on each engine
    const clocks = [q('.e-cpu .clock'), q('.e-gpu .clock')];
    const engines = [q('.e-cpu'), q('.e-gpu')];
    function render() {
      paintRelief();
      tiles.forEach((x, i) => {
        x.prob.style.clipPath = `circle(${R * fill[i]}px at ${ign.col}px ${ign.row}px)`;
        clocks[i].textContent = `${lib.format.bg(SEC[i] * fill[i], 2)} с`;
        engines[i].classList.toggle('is-ok', fill[i] >= 1);
      });
    }

    const bars = [q('.b-gpu'), q('.b-cpu')];
    const SECONDS = [241, 2172]; // report section 6: engine time of the 1 512 runs
    function setBars(v) {
      bars.forEach((bar, i) => (bar.style.transform = `scaleX(${(SECONDS[i] / SECONDS[1]) * v})`));
    }
    const facts = [q('.f-1'), q('.f-2'), q('.f-3')];
    function setFacts(build) {
      facts.forEach((f, i) => {
        f.classList.toggle('is-now', i + 1 === build);
        f.classList.toggle('is-dim', i + 1 < build);
      });
    }

    function frame(build) {
      fill[0] = fill[1] = 1;
      setBars(build >= 3 ? 1 : 0);
      setFacts(build);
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
          setFacts(0);
          render();
          // The fill follows the report's engine times on the Kresna tile (section 4): 6.95 s on the
          // CPU, 1.26 s on the GPU, shown at 0.75 of real time; the clocks show the real seconds.
          const CPU_MS = 6950 * 0.75;
          const RATIO = 6.95 / 1.26;
          a.tween({ ms: CPU_MS / RATIO, ease: a.ease.linear, onUpdate: (v) => { fill[1] = v; render(); } });
          a.tween({ ms: CPU_MS, ease: a.ease.linear, onUpdate: (v) => { fill[0] = v; render(); } });
        } else {
          frame(2);
          setFacts(3);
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
