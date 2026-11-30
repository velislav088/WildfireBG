// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 1, the problem (T-091): the view moves to the 2017 Kresna scar; its outline draws itself and
// fills with a hatch (not a colour); the burned area counts up with its source.
Deck.slide({
  id: 'problem',
  builds: 3,
  mount(el, ctx) {
    const { lib, meta, copy } = ctx;
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="panel">
         <h1 class="title"></h1>
         <p class="lead"></p>
         <p class="body"></p>
         <p class="hero number" data-beat="2"></p>
         <p class="caption" data-beat="2"></p>
         <p class="body honest" data-beat="2"></p>
       </div>`,
    );
    const q = (s) => el.querySelector(s);
    q('.title').textContent = copy.title;
    q('.lead').textContent = copy.text.lead;
    q('.body').textContent = copy.text.body;
    q('.caption').textContent = copy.text.caption;
    q(".body.honest").textContent = copy.text.honest;
    const hero = q('.hero');
    const HA = Number(copy.text.hero.replace(/\D/g, ''));
    const setHa = (v) => (hero.textContent = `${lib.format.bg(Math.round(v))} ха`);

    const rings = meta.scar.rings;
    const b = { r0: Infinity, r1: -Infinity, c0: Infinity, c1: -Infinity };
    for (const ring of rings) for (const [r, c] of ring) {
      b.r0 = Math.min(b.r0, r); b.r1 = Math.max(b.r1, r); b.c0 = Math.min(b.c0, c); b.c1 = Math.max(b.c1, c);
    }
    const overview = { view: { cx: 256, cy: 256, zoom: 1 }, focus: { x: 1380, y: 540 } };
    const framed = lib.mapview.fit(b, { x: 940, y: 72, w: 908, h: 936 }, 20);
    const mv = lib.mapview.create(el, overview);
    const scar = { progress: 0, fill: 0 };
    let pattern = null;
    let patternTheme = null;

    function hatch(ctx2) {
      if (patternTheme !== Deck.theme()) {
        const tile = document.createElement('canvas');
        tile.width = tile.height = 14;
        const t = tile.getContext('2d');
        const [r, g, bl] = lib.raster.cssColor('--deck-scar');
        t.strokeStyle = `rgb(${r} ${g} ${bl} / 0.55)`;
        t.lineWidth = 2.5;
        t.beginPath();
        t.moveTo(-2, 16); t.lineTo(16, -2);
        t.moveTo(-2, 2); t.lineTo(2, -2);
        t.moveTo(12, 16); t.lineTo(16, 12);
        t.stroke();
        pattern = ctx2.createPattern(tile, 'repeat');
        patternTheme = Deck.theme();
      }
      return pattern;
    }

    mv.layers = [
      (ctx2, view) => {
        if (scar.progress <= 0) return;
        const s = view.scale();
        const [x, y] = view.toPx(0, 0);
        lib.raster.traceRings(ctx2, rings, { scale: s, x, y });
        if (scar.fill > 0) {
          ctx2.save();
          ctx2.globalAlpha = scar.fill;
          ctx2.fillStyle = hatch(ctx2);
          ctx2.fill('evenodd');
          ctx2.restore();
        }
        const [r, g, bl] = lib.raster.cssColor('--deck-scar');
        ctx2.save();
        ctx2.strokeStyle = `rgb(${r} ${g} ${bl})`;
        ctx2.lineWidth = 3;
        ctx2.lineJoin = 'round';
        if (scar.progress < 1) {
          const L = 40000;
          ctx2.setLineDash([L * scar.progress, L]);
        }
        ctx2.stroke();
        ctx2.restore();
      },
    ];

    function frame(build) {
      const v = build >= 1 ? framed : overview;
      mv.view = { ...v.view };
      mv.focus = { ...v.focus };
      scar.progress = build >= 1 ? 1 : 0;
      scar.fill = build >= 1 ? 1 : 0;
      setHa(build >= 2 ? HA : 0);
      mv.draw();
    }

    return {
      show(build, { instant }) {
        Deck.beats(el, build);
        if (instant || build === 0) return frame(build);
        const a = lib.anim;
        if (build === 1) {
          frame(0);
          a.timeline([
            () => mv.moveTo(framed.view, 1400, framed.focus),
            () => a.tween({ ms: 1800, ease: a.ease.inOut, onUpdate: (k) => { scar.progress = k; mv.draw(); } }),
            () => a.tween({ ms: 600, onUpdate: (k) => { scar.fill = k; mv.draw(); } }),
          ]);
        } else {
          frame(1);
          a.tween({ from: 0, to: HA, ms: 1600, onUpdate: setHa });
        }
      },
      leave() {},
      onTheme() {
        mv.draw();
      },
    };
  },
});
