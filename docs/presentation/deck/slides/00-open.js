// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 0, the opening (T-091): the Kresna relief under a moving light; an ember lands at the demo
// ignition and one real member of the demo ensemble spreads with the wind; the title settles.
Deck.slide({
  id: 'open',
  builds: 3,
  mount(el, ctx) {
    const { lib, data, meta, copy } = ctx;
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="panel is-right open-panel" data-beat="2">
         <h1 class="hero"></h1>
         <p class="lead"></p>
         <p class="caption byline"></p>
       </div>
       <p class="caption map-note" data-beat="1"></p>`,
    );
    el.querySelector('.hero').textContent = copy.title;
    el.querySelector('.lead').textContent = copy.text.lead;
    el.querySelector('.byline').textContent = copy.text.byline;
    el.querySelector('.map-note').textContent = copy.text.place;

    const arrival = data['member_0.i16'];
    const fire = lib.mapview.fire(arrival);
    const FREEZE = 0.55; // the opening stops the fire part-way, with its front still burning
    const area = { x: 72, y: 72, w: 1000, h: 936 }; // left of the panel
    const framed = lib.mapview.fit(lib.mapview.bounds(arrival, fire.end * FREEZE), area, 24);
    const wide = { view: { ...framed.view, zoom: framed.view.zoom * 0.62 }, focus: framed.focus };
    const mv = lib.mapview.create(el, wide);
    const mark = lib.mapview.marker(meta.ignition);
    mv.layers = [fire.layer, mark.layer];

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
            () => fire.run(mv, 55, fire.end * FREEZE),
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
