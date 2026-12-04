// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 3, the model (T-091): a burning cell tries its eight neighbours; the formula assembles term
// by term as four cards whose values follow lib/model.js live for one watched neighbour; the wind
// rises from 0 to 6 m/s toward the east and every label follows; then the northern neighbours are
// uphill and the southern downhill.
Deck.slide({
  id: 'model',
  builds: 4,
  mount(el, ctx) {
    const { lib, copy } = ctx;
    const t = copy.text;
    const kit = lib.kit;
    el.classList.add('k-slide');
    kit.head(el, { eyebrow: t.kicker, title: copy.title, lead: t.lead, cls: 'model-head' });
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="model-terms" data-beat="1">
         ${['fuel', 'moisture', 'wind', 'slope'].map((k, i) => `${i ? '<span class="op">×</span>' : ''}<div class="k-card is-flow term t-${k}"><p class="k-name"></p><p class="k-mono expr"></p><p class="val number">0</p></div>`).join('')}
       </div>
       <div class="k-card model-result" data-beat="1">
         <div><p class="k-name r-label"></p><p class="k-big number r-p">0</p></div>
         <p class="caption k-mono r-formula"></p>
       </div>
       <svg class="layer model-grid" viewBox="0 0 1920 1080" aria-hidden="true"></svg>
       <p class="caption wind-label number"></p>
       <p class="caption model-computed"></p>`,
    );
    const q = (s) => el.querySelector(s);
    const NAMES = { fuel: t.fuel, moisture: t.moisture, wind: t.wind, slope: t.slope };
    const EXPR = { fuel: t.eFuel, moisture: t.eMoisture, wind: t.eWind, slope: t.eSlope };
    for (const k of Object.keys(NAMES)) {
      q(`.t-${k} .k-name`).textContent = NAMES[k];
      q(`.t-${k} .expr`).textContent = EXPR[k];
    }
    q('.r-formula').textContent = t.formula;
    q('.model-computed').textContent = t.computed;
    const stepsOl = kit.steps(el, [
      { title: t.s1, text: t.s1d },
      { title: t.s2, text: t.calm },
      { title: t.s3, text: t.windy },
      { title: t.s4, text: t.uphill },
    ]);

    const NS = 'http://www.w3.org/2000/svg';
    const svg = q('.model-grid');
    const SIZE = 156;
    const GAP = 62;
    const CX = 1440;
    const CY = 478;
    const make = (name, attrs, parent = svg) => {
      const n = document.createElementNS(NS, name);
      for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
      parent.appendChild(n);
      return n;
    };
    const defs = make('defs', {});
    const marker = make('marker', { id: 'tip', viewBox: '0 0 10 10', refX: 6, refY: 5, markerWidth: 3, markerHeight: 3, orient: 'auto' }, defs);
    make('path', { d: 'M0,0 L10,5 L0,10 z', class: 'tip' }, marker);
    const glow = make('filter', { id: 'model-glow', x: '-50%', y: '-50%', width: '200%', height: '200%' }, defs);
    make('feGaussianBlur', { stdDeviation: 14 }, glow);
    const cellXY = (dr, dc) => [CX + dc * (SIZE + GAP), CY + dr * (SIZE + GAP)];
    make('circle', { cx: CX, cy: CY, r: SIZE * 0.62, class: 'halo', filter: 'url(#model-glow)' });
    const cells = [];
    for (let dr = -1; dr <= 1; dr++) {
      for (let dc = -1; dc <= 1; dc++) {
        const [x, y] = cellXY(dr, dc);
        const g = make('g', { class: dr === 0 && dc === 0 ? 'cell burning' : 'cell' });
        make('rect', { x: x - SIZE / 2, y: y - SIZE / 2, width: SIZE, height: SIZE, rx: 24 }, g);
        const label = make('text', { x, y: y + 16, 'text-anchor': 'middle' }, g);
        cells.push({ dr, dc, g, label });
      }
    }
    // The cell size, as a dimension line under the bottom row.
    const dim = make('g', { class: 'dim' });
    const [bx, by] = cellXY(1, 1);
    const dx = bx + SIZE / 2 + 28;
    make('line', { x1: dx, y1: by - SIZE / 2, x2: dx, y2: by + SIZE / 2 }, dim);
    make('line', { x1: dx - 10, y1: by - SIZE / 2, x2: dx + 10, y2: by - SIZE / 2 }, dim);
    make('line', { x1: dx - 10, y1: by + SIZE / 2, x2: dx + 10, y2: by + SIZE / 2 }, dim);
    make('text', { x: dx + 18, y: by + 8, 'text-anchor': 'start' }, dim).textContent = t.cell;
    const arrows = make('g', { class: 'attempts' }); // drawn over the cells, across the gaps
    const lines = lib.model.DR.map((dr, n) => {
      const dc = lib.model.DC[n];
      const len = Math.hypot(dr, dc);
      const k = dc && dr ? Math.SQRT2 : 1;
      const reach = SIZE / 2 + 8;
      const x1 = CX + (dc / len) * reach * k;
      const y1 = CY + (dr / len) * reach * k;
      const [x2, y2] = cellXY(dr, dc);
      const end = [x2 - (dc / len) * (reach + 12) * k, y2 - (dr / len) * (reach + 12) * k];
      return make('line', { x1, y1, x2: end[0], y2: end[1], class: 'attempt', 'marker-end': 'url(#tip)' }, arrows);
    });
    const windArrow = make('g', { class: 'wind' });
    make('line', { x1: CX - 300, y1: CY - 340, x2: CX + 300, y2: CY - 340 }, windArrow);
    make('path', { d: `M${CX + 300},${CY - 356} L${CX + 326},${CY - 340} L${CX + 300},${CY - 324} z` }, windArrow);
    const windLabel = q('.wind-label');

    const state = { speed: 0, slope: 0, watch: 2 };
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
    const val = (k) => q(`.t-${k} .val`);
    const rp = q('.r-p');
    const rl = q('.r-label');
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
        c.g.classList.toggle('watched', n === state.watch);
        lines[n].setAttribute('stroke-width', String(3 + 44 * p));
      }
      // The four factors for the watched neighbour, as the model multiplies them.
      const n = state.watch;
      const tanS = -lib.model.DR[n] * state.slope;
      const cos = lib.model.windCosTheta(b.towardDeg, n);
      const w = Math.exp(b.windCoefficient * state.speed * cos);
      const s = Math.exp(b.slopeCoefficient * tanS);
      val('fuel').textContent = lib.format.bg(b.base, 2);
      val('moisture').textContent = lib.format.bg(b.moisture, 2);
      val('wind').textContent = lib.format.bg(w, 2);
      val('slope').textContent = lib.format.bg(s, 2);
      q('.t-wind').classList.toggle('is-now', state.speed > 0.05 && state.slope === 0);
      q('.t-slope').classList.toggle('is-now', state.slope > 0);
      rp.textContent = `p = ${lib.format.bg(lib.model.ignitionP({ ...b, speed: state.speed, n, tanS }), 3)}`;
      rl.textContent = n === 2 ? t.watchE : t.watchNE;
      windArrow.style.opacity = String(Math.min(1, state.speed / 2));
      windLabel.textContent = `${t.windLabel} ${lib.format.bg(state.speed, 1)} м/с`;
      windLabel.style.opacity = String(Math.min(1, state.speed / 2));
    }

    function frame(build) {
      state.speed = build >= 2 ? 6 : 0;
      state.slope = build >= 3 ? 0.25 : 0;
      state.watch = build >= 3 ? 1 : 2;
      kit.setSteps(stepsOl, build);
      render();
    }

    return {
      show(build, { instant }) {
        Deck.beats(el, build);
        if (instant || build < 2) return frame(build);
        const a = lib.anim;
        if (build === 2) {
          frame(1);
          kit.setSteps(stepsOl, 2);
          a.tween({ from: 0, to: 6, ms: 2600, ease: a.ease.inOut, onUpdate: (v) => { state.speed = v; render(); } });
        } else {
          frame(2);
          kit.setSteps(stepsOl, 3);
          state.watch = 1;
          a.tween({ from: 0, to: 0.25, ms: 1600, ease: a.ease.inOut, onUpdate: (v) => { state.slope = v; render(); } });
        }
      },
      leave() {},
    };
  },
});
