// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 1, the problem (T-091): three forces that turn a fire; the view moves to the 2017 Kresna
// scar, its outline draws itself and fills with a hatch (not a colour) while a timeline places the
// two Sentinel-2 images around the fire; the burned area counts up, also as cells of the model.
Deck.slide({
  id: 'problem',
  builds: 3,
  mount(el, ctx) {
    const { lib, meta, copy } = ctx;
    const t = copy.text;
    const kit = lib.kit;
    el.classList.add('k-slide');
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="prob-col">
         <p class="k-eyebrow p-kick"></p>
         <h1 class="title"></h1>
         <p class="lead p-lead"></p>
         <p class="k-text p-body"></p>
         <div class="prob-forces">
           ${['wind', 'slope', 'fuel'].map((k, i) => `<div class="k-card is-flow force">${kit.icon(k, i === 0)}<div><p class="k-kicker f${i}"></p><p class="k-name f${i}d"></p></div></div>`).join('')}
         </div>
         <div class="k-card is-flow prob-time" data-beat="1">
           <p class="k-name p-tl"></p>
           <div class="tl">
             <span class="tl-axis"></span><span class="tl-fire"></span>
             <span class="tl-dot d0"></span><span class="tl-dot d1"></span>
             <span class="caption tl-l0"></span><span class="caption tl-lf"></span><span class="caption tl-l1"></span>
           </div>
         </div>
         <div class="prob-hero" data-beat="2">
           <p class="k-big number p-ha">0</p>
           <div><p class="k-text p-cap"></p><p class="k-name p-cells"></p></div>
         </div>
         <p class="body honest p-honest" data-beat="2"></p>
       </div>
       <p class="k-chip is-ember prob-tag" data-beat="1"></p>`,
    );
    const q = (s) => el.querySelector(s);
    q('.p-kick').textContent = t.kicker;
    q('.title').textContent = copy.title;
    q('.p-lead').textContent = t.lead;
    q('.p-body').textContent = t.body;
    for (const i of [0, 1, 2]) {
      q(`.f${i}`).textContent = t[`f${i}`];
      q(`.f${i}d`).textContent = t[`f${i}d`];
    }
    q('.p-tl').textContent = t.tl;
    q('.tl-l0').textContent = t.tl0;
    q('.tl-lf').textContent = t.tlFire;
    q('.tl-l1').textContent = t.tl1;
    q('.p-cap').textContent = t.caption;
    q('.p-honest').textContent = t.honest;
    q('.prob-tag').textContent = t.tag;
    const hero = q('.p-ha');
    const HA = Number(t.hero.replace(/\D/g, ''));
    const cellHa = (meta.cell_size_m * meta.cell_size_m) / 10000;
    const cells = q('.p-cells');
    const setHa = (v) => {
      hero.innerHTML = `${lib.format.bg(Math.round(v))}<small>ха</small>`;
      cells.textContent = `≈ ${lib.format.bg(Math.round(v / cellHa / 100) * 100)} ${t.cells}`;
    };

    const rings = meta.scar.rings;
    const b = { r0: Infinity, r1: -Infinity, c0: Infinity, c1: -Infinity };
    for (const ring of rings) for (const [r, c] of ring) {
      b.r0 = Math.min(b.r0, r); b.r1 = Math.max(b.r1, r); b.c0 = Math.min(b.c0, c); b.c1 = Math.max(b.c1, c);
    }
    const overview = { view: { cx: 256, cy: 256, zoom: 1 }, focus: { x: 1380, y: 540 } };
    const framed = lib.mapview.fit(b, { x: 980, y: 72, w: 880, h: 936 }, 20);
    const mv = lib.mapview.create(el, overview);
    const scar = { progress: 0, fill: 0 };
    let pattern = null;
    let patternTheme = null;

    function hatch(ctx2) {
      if (patternTheme !== Deck.theme()) {
        const tile = document.createElement('canvas');
        tile.width = tile.height = 14;
        const g = tile.getContext('2d');
        const [r, gg, bl] = lib.raster.cssColor('--deck-scar');
        g.strokeStyle = `rgb(${r} ${gg} ${bl} / 0.55)`;
        g.lineWidth = 2.5;
        g.beginPath();
        g.moveTo(-2, 16); g.lineTo(16, -2);
        g.moveTo(-2, 2); g.lineTo(2, -2);
        g.moveTo(12, 16); g.lineTo(16, 12);
        g.stroke();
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
    // The map sits on the right; the text column gets a solid ground on the left.
    const tl = q('.tl');
    const forces = Array.from(el.querySelectorAll('.force'));

    function frame(build) {
      const v = build >= 1 ? framed : overview;
      mv.view = { ...v.view };
      mv.focus = { ...v.focus };
      scar.progress = build >= 1 ? 1 : 0;
      scar.fill = build >= 1 ? 1 : 0;
      tl.style.setProperty('--k', build >= 1 ? '1' : '0');
      forces.forEach((f) => f.classList.toggle('is-dim', build >= 2));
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
          tl.style.setProperty('--k', '0');
          a.tween({ ms: 2200, ease: a.ease.inOut, onUpdate: (k) => tl.style.setProperty('--k', String(k)) });
          a.timeline([
            () => mv.moveTo(framed.view, 1400, framed.focus),
            () => a.tween({ ms: 1800, ease: a.ease.inOut, onUpdate: (k) => { scar.progress = k; mv.draw(); } }),
            () => a.tween({ ms: 600, onUpdate: (k) => { scar.fill = k; mv.draw(); } }),
          ]);
        } else {
          frame(1);
          forces.forEach((f) => f.classList.add('is-dim'));
          a.tween({ from: 0, to: HA, ms: 1600, ease: a.ease.out, onUpdate: setHa });
        }
      },
      leave() {},
      onTheme() {
        mv.draw();
      },
    };
  },
});
