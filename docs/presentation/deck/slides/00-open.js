// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 0, the opening (T-091): the Kresna relief under a moving light; an ember lands at the demo
// ignition and one real member of the demo ensemble spreads with the wind while a live readout counts
// the engine's steps, the time they stand for and the area reached; then the title settles with the
// project's numbers.
Deck.slide({
  id: 'open',
  builds: 3,
  mount(el, ctx) {
    const { lib, data, meta, copy } = ctx;
    const t = copy.text;
    const kit = lib.kit;
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="k-glass open-hud" data-beat="1">
         <p class="k-live"></p>
         <div class="k-hud">
           <div><b class="h-step">0</b><span class="l-step"></span></div>
           <div><b class="h-min">0</b><span class="l-min"></span></div>
           <div><b class="h-ha">0</b><span class="l-ha"></span></div>
         </div>
         <div class="open-wind"><span class="arrow" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M12 3v18M6 15l6 6 6-6"/></svg></span><span class="caption w-label"></span></div>
       </div>
       <div class="k-glass open-panel" data-beat="2">
         <p class="k-eyebrow e-kick"></p>
         <h1 class="hero"></h1>
         <p class="lead o-lead"></p>
         <ul class="k-chips o-facts"></ul>
         <hr class="k-rule" />
         <p class="caption byline"></p>
       </div>
       <p class="caption map-note" data-beat="1"></p>`,
    );
    const q = (s) => el.querySelector(s);
    q('.hero').textContent = copy.title;
    q('.o-lead').textContent = t.lead;
    q('.byline').textContent = t.byline;
    q('.map-note').textContent = t.place;
    q('.e-kick').textContent = t.kicker;
    q('.k-live').textContent = t.live;
    q('.l-step').textContent = t.hStep;
    q('.l-min').textContent = t.hMin;
    q('.l-ha').textContent = t.hHa;
    q('.w-label').textContent = t.wind;
    for (const k of ['f1', 'f2', 'f3', 'f4']) {
      const li = document.createElement('li');
      li.className = 'k-chip';
      li.textContent = t[k];
      q('.o-facts').appendChild(li);
    }
    q('.open-wind .arrow').style.transform = `rotate(${meta.wind.toward_deg - 180}deg)`;

    const arrival = data['member_0.i16'];
    const fire = lib.mapview.fire(arrival);
    const FREEZE = 0.55; // the opening stops the fire part-way, with its front still burning
    const area = { x: 72, y: 72, w: 1000, h: 936 }; // left of the panel
    const framed = lib.mapview.fit(lib.mapview.bounds(arrival, fire.end * FREEZE), area, 24);
    const wide = { view: { ...framed.view, zoom: framed.view.zoom * 0.62 }, focus: framed.focus };
    const mv = lib.mapview.create(el, wide);
    const mark = lib.mapview.marker(meta.ignition);

    // Cells reached by step s: a cumulative count of the arrival raster.
    let last = 0;
    for (const a of arrival) if (a > last) last = a;
    const reached = new Uint32Array(last + 2);
    for (const a of arrival) if (a >= 0) reached[a + 1]++;
    for (let s = 1; s < reached.length; s++) reached[s] += reached[s - 1];
    const cellHa = (meta.cell_size_m * meta.cell_size_m) / 10000;
    const stepS = meta.time_step_s;
    const hud = { step: q('.h-step'), min: q('.h-min'), ha: q('.h-ha') };
    function readout() {
      const s = Math.max(0, Math.min(last, Math.floor(fire.t)));
      const n = fire.t <= 0 ? 0 : reached[s + 1];
      hud.step.textContent = lib.format.bg(s);
      hud.min.textContent = lib.format.bg(Math.round((s * stepS) / 60));
      hud.ha.textContent = lib.format.bg(Math.round(n * cellHa));
    }
    mv.layers = [fire.layer, mark.layer, () => readout()];

    // Warm the cache of the light sweep while the speaker greets the jury.
    const warm = () => {
      for (let az = 225; az <= 315; az += lib.terrain.STEP_DEG) lib.terrain.bitmap({ azimuthDeg: az });
    };
    (root => (root.requestIdleCallback ? root.requestIdleCallback(warm) : setTimeout(warm, 0)))(globalThis);

    function frame(build) {
      mv.terrainAlpha = 1;
      mv.light.azimuthDeg = 315;
      mv.view = { ...framed.view };
      mv.focus = { ...framed.focus };
      if (build < 1) {
        mv.view = { ...wide.view };
        mark.alpha = 0;
        fire.t = 0;
      } else {
        mark.alpha = 1;
        mark.scale = 1;
        mark.pulse = 0;
        fire.t = fire.end * FREEZE;
      }
      el.classList.toggle('is-burning', false);
      mv.draw();
    }

    return {
      show(build, { instant }) {
        lib.anim.cancelAll();
        Deck.beats(el, build);
        if (instant) return frame(build);
        const a = lib.anim;
        if (build === 0) {
          frame(0);
          mv.terrainAlpha = 0;
          a.tween({ ms: 1400, onUpdate: (k) => { mv.terrainAlpha = k; mv.draw(); } });
          a.tween({ from: 225, to: 315, ms: 3200, ease: a.ease.inOut, onUpdate: (z) => { mv.light.azimuthDeg = z; mv.draw(); } });
        } else if (build === 1) {
          frame(0);
          a.timeline([
            () => mv.moveTo(framed.view, 1200, framed.focus),
            () => mark.drop(mv),
            () => { el.classList.add('is-burning'); return fire.run(mv, 55, fire.end * FREEZE); },
            () => { el.classList.remove('is-burning'); return Promise.resolve(true); },
          ]);
        } else {
          frame(2);
        }
      },
      leave() {},
      onTheme() {
        warm();
        mv.draw();
      },
    };
  },
});
