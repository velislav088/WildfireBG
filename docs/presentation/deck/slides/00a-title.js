// SPDX-License-Identifier: GPL-3.0-or-later
// The title slide: the event and the category, the project's name, what it does, the author, the
// school and the supervisor, and the project in a few facts; beside it the probability map of the
// demo run (500 members) over the Kresna relief, which grows out from the ignition under a moving light.
Deck.slide({
  id: 'title',
  builds: 1,
  mount(el, ctx) {
    const { lib, data, meta, copy } = ctx;
    const t = copy.text;
    const kit = lib.kit;
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="ttl-col">
         <div class="ttl-event">${kit.icon('trophy', true)}<div><p class="k-kicker ev"></p><p class="k-name ev-year"></p></div></div>
         <p class="k-chip is-ember ttl-cat"></p>
         <h1 class="ttl-name"></h1>
         <p class="lead ttl-tag"></p>
         <div class="k-card is-flow ttl-people">
           <div class="tp-row tp-author">${kit.icon('user')}<div><p class="k-kicker a-name"></p><p class="k-text a-class"></p></div></div>
           <div class="tp-row">${kit.icon('school')}<div><p class="k-text a-school"></p><p class="k-name a-town"></p></div></div>
           <div class="tp-row">${kit.icon('book')}<div><p class="k-name a-suplabel"></p><p class="k-text a-sup"></p></div></div>
         </div>
         <ul class="k-chips ttl-facts"></ul>
         <p class="caption ttl-repo"></p>
       </div>
       <p class="k-chip ttl-mapnote"></p>`,
    );
    const q = (s) => el.querySelector(s);
    q('.ev').textContent = t.event;
    q('.ev-year').textContent = t.year;
    q('.ttl-cat').textContent = t.category;
    q('.ttl-name').textContent = copy.title;
    q('.ttl-tag').textContent = t.tagline;
    q('.a-name').textContent = t.author;
    q('.a-class').textContent = t.klass;
    q('.a-school').textContent = t.school;
    q('.a-town').textContent = t.town;
    q('.a-suplabel').textContent = t.supLabel;
    q('.a-sup').textContent = t.supervisor;
    q('.ttl-repo').textContent = t.repo;
    q('.ttl-mapnote').textContent = t.mapNote;
    for (const k of ['f1', 'f2', 'f3', 'f4']) {
      const li = document.createElement('li');
      li.className = 'k-chip is-on';
      li.textContent = t[k];
      q('.ttl-facts').appendChild(li);
    }

    // The demo run's probability on the relief, on the right of the stage.
    const counts = data['demo_counts.u16'];
    const { rows, cols } = meta;
    const b = lib.mapview.bounds(counts);
    const framed = lib.mapview.fit(b, { x: 40, y: 60, w: 860, h: 960 }, 8);
    const mv = lib.mapview.create(el, framed);
    const prob = lib.raster.layer(rows, cols);
    lib.raster.drawProbability(prob, counts, meta.demo.size, 0.9);
    const mark = lib.mapview.marker(meta.ignition);
    mark.alpha = 1;
    const ign = meta.ignition;
    const R = Math.hypot(Math.max(ign.row - b.r0, b.r1 - ign.row), Math.max(ign.col - b.c0, b.c1 - ign.col)) + 2;
    const S = { grow: 1 };
    mv.layers = [
      (c2, v) => {
        if (S.grow <= 0) return;
        c2.save();
        if (S.grow < 1) {
          // The probability grows out from the ignition, as the ensemble spreads.
          const [x, y] = v.toPx(ign.row + 0.5, ign.col + 0.5);
          const [x1] = v.toPx(ign.row + 0.5, ign.col + 0.5 + R);
          c2.beginPath();
          c2.arc(x, y, Math.abs(x1 - x) * S.grow, 0, Math.PI * 2);
          c2.clip();
        }
        mv.drawGrid(prob.canvas, { alpha: 1, smooth: false });
        c2.restore();
      },
      mark.layer,
    ];

    return {
      show(build, { instant }) {
        mv.light.azimuthDeg = 315;
        if (instant) {
          S.grow = 1;
          return mv.draw();
        }
        const a = lib.anim;
        S.grow = 0;
        mv.draw();
        a.tween({ from: 255, to: 315, ms: 2600, ease: a.ease.inOut, onUpdate: (z) => { mv.light.azimuthDeg = z; mv.draw(); } });
        a.timeline([
          () => a.wait(400),
          () => a.tween({ ms: 2200, ease: a.ease.out, onUpdate: (k) => { S.grow = k; mv.draw(); } }),
        ]);
      },
      leave() {},
      onTheme() {
        mv.draw();
      },
    };
  },
});
