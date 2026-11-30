// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 3, the model (T-091): a burning cell tries its eight neighbours; the formula assembles term
// by term; the wind rises from 0 to 6 m/s toward the east and every label follows lib/model.js
// live; then the northern neighbours are uphill and the southern downhill.
Deck.slide({
  id: 'model',
  builds: 4,
  mount(el, ctx) {
    const { lib, copy } = ctx;
    const t = copy.text;
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="panel model-panel">
         <h1 class="title"></h1>
         <p class="lead m-lead"></p>
         <p class="formula" data-beat="1">
           <span class="term">p</span><span class="op">=</span>
           <span class="term t1"></span><span class="op">×</span>
           <span class="term t2"></span><span class="op">×</span>
           <span class="term t3"></span><span class="op">×</span>
           <span class="term t4"></span>
         </p>
         <p class="caption m-formula" data-beat="1"></p>
         <p class="body m-calm" data-beat="2"></p>
         <p class="body m-windy" data-beat="2"></p>
         <p class="body m-uphill" data-beat="3"></p>
         <p class="caption m-computed" data-beat="2"></p>
       </div>
       <svg class="layer model-grid" viewBox="0 0 1920 1080" aria-hidden="true"></svg>
       <p class="caption wind-label number"></p>`,
    );
    const q = (s) => el.querySelector(s);
    q('.title').textContent = copy.title;
    q('.m-lead').textContent = t.lead;
    q('.t1').textContent = t.fuel;
    q('.t2').textContent = t.moisture;
    q('.t3').textContent = t.wind;
    q('.t4').textContent = t.slope;
    q('.m-formula').textContent = t.formula;
    q('.m-calm').textContent = t.calm;
    q('.m-windy').textContent = t.windy;
    q('.m-uphill').textContent = t.uphill;
    q('.m-computed').textContent = t.computed;

    const NS = 'http://www.w3.org/2000/svg';
    const svg = q('.model-grid');
    const SIZE = 190;
    const GAP = 78;
    const CX = 1380;
    const CY = 560;
    const make = (name, attrs, parent = svg) => {
      const n = document.createElementNS(NS, name);
      for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
      parent.appendChild(n);
      return n;
    };
    const cellXY = (dr, dc) => [CX + dc * (SIZE + GAP), CY + dr * (SIZE + GAP)];
    const cells = [];
    for (let dr = -1; dr <= 1; dr++) {
      for (let dc = -1; dc <= 1; dc++) {
        const [x, y] = cellXY(dr, dc);
        const g = make('g', { class: dr === 0 && dc === 0 ? 'cell burning' : 'cell' });
        make('rect', { x: x - SIZE / 2, y: y - SIZE / 2, width: SIZE, height: SIZE, rx: 28 }, g);
        const label = make('text', { x, y: y + 18, 'text-anchor': 'middle' }, g);
        cells.push({ dr, dc, g, label });
      }
    }
    const arrows = make('g', { class: 'attempts' }); // drawn over the cells, across the gaps
    const lines = lib.model.DR.map((dr, n) => {
      const dc = lib.model.DC[n];
      const len = Math.hypot(dr, dc);
      const reach = SIZE / 2 + 10;
      const [x1, y1] = [CX + (dc / len) * reach * (dc && dr ? Math.SQRT2 : 1), CY + (dr / len) * reach * (dc && dr ? Math.SQRT2 : 1)];
      const [x2, y2] = cellXY(dr, dc);
      const end = [x2 - (dc / len) * (reach + 14) * (dc && dr ? Math.SQRT2 : 1), y2 - (dr / len) * (reach + 14) * (dc && dr ? Math.SQRT2 : 1)];
      return make('line', { x1, y1, x2: end[0], y2: end[1], class: 'attempt', 'marker-end': 'url(#tip)' }, arrows);
    });
    const defs = make('defs', {});
    const marker = make('marker', { id: 'tip', viewBox: '0 0 10 10', refX: 6, refY: 5, markerWidth: 3, markerHeight: 3, orient: 'auto' }, defs);
    make('path', { d: 'M0,0 L10,5 L0,10 z', class: 'tip' }, marker);
    const windArrow = make('g', { class: 'wind' });
    make('line', { x1: CX - 330, y1: CY - 400, x2: CX + 330, y2: CY - 400 }, windArrow);
    make('path', { d: `M${CX + 330},${CY - 416} L${CX + 356},${CY - 400} L${CX + 330},${CY - 384} z` }, windArrow);
    const windLabel = q('.wind-label');

    const state = { speed: 0, slope: 0 };
    // Grass on flat ground, from the engine's own parameters (meta.model, baked from spread_model.yaml).
    const base = () => {
      const m = Deck.meta.model;
      return {
        base: m.fuel['1'].base_ignition,
        moisture: m.fuel_moisture_fraction,
        cap: m.max_ignition_probability,
        windCoefficient: m.wind_coefficient,
        slopeCoefficient: m.slope_coefficient,
        towardDeg: 90,
      };
    };
    function render() {
      const b = base();
      for (let n = 0; n < 8; n++) {
        const dr = lib.model.DR[n];
        const tanS = -dr * state.slope; // northern neighbours uphill, southern downhill
        const p = lib.model.ignitionP({ ...b, speed: state.speed, n, tanS });
        const c = cells.find((x) => x.dr === dr && x.dc === lib.model.DC[n]);
        c.label.textContent = lib.format.bg(p, 3);
        c.g.classList.toggle('uphill', tanS > 0);
        c.g.classList.toggle('downhill', tanS < 0);
        lines[n].setAttribute('stroke-width', String(3 + 44 * p));
      }
      windArrow.style.opacity = String(Math.min(1, state.speed / 2));
      windLabel.textContent = `${t.windLabel} ${lib.format.bg(state.speed, 1)} м/с`;
      windLabel.style.opacity = String(Math.min(1, state.speed / 2));
    }

    function frame(build) {
      state.speed = build >= 2 ? 6 : 0;
      state.slope = build >= 3 ? 0.25 : 0;
      render();
    }

    return {
      show(build, { instant }) {
        Deck.beats(el, build);
        if (instant || build < 2) return frame(build);
        const a = lib.anim;
        if (build === 2) {
          frame(1);
          a.tween({ from: 0, to: 6, ms: 2600, ease: a.ease.inOut, onUpdate: (v) => { state.speed = v; render(); } });
        } else {
          frame(2);
          a.tween({ from: 0, to: 0.25, ms: 1600, ease: a.ease.inOut, onUpdate: (v) => { state.slope = v; render(); } });
        }
      },
      leave() {},
    };
  },
});
