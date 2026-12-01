// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 4, the live demo cue (T-091): the app's three steps, which are a real sequence. They start
// outlined (to do) and fill one after another (next: ember ring; done: filled), as in the app. The
// speaker then switches to the app; key D opens the in-deck simulation instead.
Deck.slide({
  id: 'demo',
  builds: 1,
  mount(el, ctx) {
    const { lib, meta, copy } = ctx;
    const t = copy.text;
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="panel demo-panel">
         <h1 class="hero"></h1>
         <p class="lead d-lead"></p>
         <ol class="steps">
           ${[1, 2, 3].map((i) => `<li class="step"><span class="dot">${i}</span><span><strong class="s${i}"></strong><span class="caption s${i}d"></span></span></li>`).join('')}
         </ol>
         <p class="body d-cue"></p>
         <p class="caption d-fallback"></p>
       </div>`,
    );
    const q = (s) => el.querySelector(s);
    q('.hero').textContent = copy.title;
    q('.d-lead').textContent = t.lead;
    for (const i of [1, 2, 3]) {
      q(`.s${i}`).textContent = t[`s${i}`];
      q(`.s${i}d`).textContent = t[`s${i}d`];
    }
    q('.d-cue').textContent = t.cue;
    q('.d-fallback').textContent = t.fallback;

    const mv = lib.mapview.create(el, { view: { cx: meta.ignition.col, cy: meta.ignition.row, zoom: 2.4 }, focus: { x: 1380, y: 540 } });
    const mark = lib.mapview.marker(meta.ignition);
    mark.alpha = 1;
    mv.layers = [mark.layer];
    const steps = Array.from(el.querySelectorAll('.step'));

    function setSteps(k) {
      // k steps done; the next one has the ember ring
      steps.forEach((s, i) => {
        s.classList.toggle('is-done', i < k);
        s.classList.toggle('is-next', i === k);
      });
    }

    return {
      show(build, { instant }) {
        mv.draw();
        if (instant) return setSteps(3);
        setSteps(0);
        const a = lib.anim;
        a.timeline([1, 2, 3].map((k) => () => a.wait(650).then((ok) => { if (ok) setSteps(k); return ok; })));
      },
      leave() {},
      onTheme() {
        mv.draw();
      },
    };
  },
});
