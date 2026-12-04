// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 4, the live demo cue (T-091): the app as a browser window over the Kresna map, with the
// ignition and the wind of the demo run; the app's three steps, which are a real sequence, fill one
// after another (next: ember ring; done: filled), as in the app; what to watch for; the run's
// numbers; and the way out without a network (key D opens the in-deck simulation).
Deck.slide({
  id: 'demo',
  builds: 1,
  mount(el, ctx) {
    const { lib, meta, copy } = ctx;
    const t = copy.text;
    const kit = lib.kit;
    el.classList.add('k-slide');
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="demo-window" aria-hidden="true">
         <div class="demo-bar"><i></i><i></i><i></i><span class="demo-url"></span><span class="k-live d-live"></span></div>
         <div class="demo-wind"><span class="arrow"><svg viewBox="0 0 24 24"><path d="M12 3v18M6 15l6 6 6-6"/></svg></span><span class="caption d-windl"></span></div>
       </div>
       <div class="demo-col">
         <p class="k-eyebrow d-kick"></p>
         <h1 class="hero"></h1>
         <p class="lead d-lead"></p>
         <div class="demo-steps"></div>
         <div class="k-card is-flow demo-watch">
           <p class="k-kicker d-wt"></p>
           <ul class="demo-list">${[1, 2, 3].map((i) => `<li><span class="tick">${kit.icon('check')}</span><span class="k-text w${i}"></span></li>`).join('')}</ul>
         </div>
         <div class="demo-cue"><p class="body honest d-cue"></p><p class="caption d-fallback"><span class="k-key">D</span><span class="fb"></span></p></div>
       </div>
       <ul class="k-props demo-facts"></ul>`,
    );
    const q = (s) => el.querySelector(s);
    q('.d-kick').textContent = t.kicker;
    q('.hero').textContent = copy.title;
    q('.d-lead').textContent = t.lead;
    q('.d-wt').textContent = t.watch;
    for (const i of [1, 2, 3]) q(`.w${i}`).textContent = t[`w${i}`];
    q('.d-cue').textContent = t.cue;
    q('.fb').textContent = t.fallback;
    q('.demo-url').textContent = t.url;
    q('.d-live').textContent = t.live;
    q('.d-windl').textContent = t.windNote;
    q('.demo-wind .arrow').style.transform = `rotate(${meta.wind.toward_deg - 180}deg)`;
    for (const k of ['p1', 'p2', 'p3']) {
      const li = document.createElement('li');
      li.textContent = t[k];
      q('.demo-facts').appendChild(li);
    }
    const stepsOl = kit.steps(q('.demo-steps'), [1, 2, 3].map((i) => ({ title: t[`s${i}`], text: t[`s${i}d`] })), { column: true });

    const mv = lib.mapview.create(el, { view: { cx: meta.ignition.col, cy: meta.ignition.row, zoom: 2.2 }, focus: { x: 1404, y: 590 } });
    const mark = lib.mapview.marker(meta.ignition);
    mark.alpha = 1;
    mv.layers = [mark.layer];
    const facts = Array.from(el.querySelectorAll('.demo-facts li'));

    function setFacts(on) {
      facts.forEach((f) => f.classList.toggle('is-on', on));
    }

    return {
      show(build, { instant }) {
        mv.draw();
        if (instant) {
          kit.setSteps(stepsOl, 3);
          return setFacts(true);
        }
        kit.setSteps(stepsOl, 0);
        setFacts(false);
        const a = lib.anim;
        a.timeline([
          ...[1, 2, 3].map((k) => () => a.wait(750).then((ok) => { if (ok) kit.setSteps(stepsOl, k); return ok; })),
          () => a.wait(300).then((ok) => { if (ok) setFacts(true); return ok; }),
        ]);
      },
      leave() {},
      onTheme() {
        mv.draw();
      },
    };
  },
});
