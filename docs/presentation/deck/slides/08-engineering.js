// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 8, engineering (T-091): the four test counts of report section 8 count up as four cards with
// their tools; then the CI pipeline that runs on every change, stage by stage (the jobs of
// .github/workflows/ci.yml); then the security measures and the standards. The implementation
// criterion (35 points) names version control and automated testing; this slide is where the jury
// sees both.
Deck.slide({
  id: 'engineering',
  builds: 3,
  mount(el, ctx) {
    const { lib, copy } = ctx;
    const t = copy.text;
    const kit = lib.kit;
    el.classList.add('k-slide');
    kit.head(el, { eyebrow: t.kicker, title: copy.title, lead: t.tests });
    const ICON = ['cpu', 'db', 'globe', 'play'];
    el.insertAdjacentHTML(
      'beforeend',
      `<ul class="k-props"><li class="is-on eng-total"></li></ul>
       <div class="eng-counts">
         ${[1, 2, 3, 4].map((i) => `<div class="k-card is-flow eng-count">
            <div class="ec-top">${kit.icon(ICON[i - 1], i === 4)}<span class="k-chip tool t${i}"></span></div>
            <p class="k-big number c${i}">0</p><p class="k-text l${i}"></p>
          </div>`).join('')}
       </div>
       <div class="k-card eng-ci" data-beat="1">
         <p class="k-name ci-h"></p>
         <ol class="ci-stages"></ol>
       </div>
       <div class="eng-bottom" data-beat="2">
         <section class="k-card is-flow eng-sec">
           <p class="k-kicker h-sec"></p>
           <ul class="eng-list sec"></ul>
         </section>
         <section class="k-card is-flow eng-std">
           <p class="k-kicker h-std"></p>
           <ul class="k-chips std"></ul>
         </section>
       </div>`,
    );
    const q = (s) => el.querySelector(s);
    for (const i of [1, 2, 3, 4]) {
      q(`.l${i}`).textContent = t[`l${i}`];
      q(`.t${i}`).textContent = t[`t${i}`];
    }
    q('.h-sec').textContent = t.hSec;
    q('.h-std').textContent = t.hStd;
    q('.ci-h').textContent = t.ci;
    for (const k of ['sec1', 'sec2', 'sec3']) {
      const li = document.createElement('li');
      li.innerHTML = `${kit.icon('shield')}<span class="k-text"></span>`;
      li.querySelector('.k-text').textContent = t[k];
      q('.sec').appendChild(li);
    }
    for (const k of ['std1', 'std2', 'std3', 'std4', 'std5']) {
      const li = document.createElement('li');
      li.className = 'k-chip is-on';
      li.textContent = t[k];
      q('.std').appendChild(li);
    }
    const stages = String(t.ciStages).split('|').map((s) => s.split('='));
    for (const [name, what] of stages) {
      const li = document.createElement('li');
      li.innerHTML = `<span class="ci-dot">${kit.icon('check')}</span><b></b><span class="caption"></span>`;
      li.querySelector('b').textContent = name;
      li.querySelector('.caption').textContent = what;
      q('.ci-stages').appendChild(li);
    }
    const N = [1, 2, 3, 4].map((i) => Number(t[`n${i}`]));
    const total = N.reduce((a, n) => a + n, 0);
    const totalEl = q('.eng-total');
    const set = (k) => {
      N.forEach((n, i) => (q(`.c${i + 1}`).textContent = lib.format.bg(Math.round(n * k))));
      totalEl.textContent = `${lib.format.bg(Math.round(total * k))} ${t.total}`;
    };
    const ci = Array.from(el.querySelectorAll('.ci-stages li'));
    const setCi = (k) => ci.forEach((li, i) => li.classList.toggle('is-ok', i < k));

    return {
      show(build, { instant }) {
        Deck.beats(el, build);
        const a = lib.anim;
        if (instant || build > 0) {
          set(1);
          setCi(build >= 1 ? ci.length : 0);
          if (!instant && build === 1) {
            setCi(0);
            a.timeline(ci.map((_, i) => () => a.wait(260).then((ok) => { if (ok) setCi(i + 1); return ok; })));
          }
          return;
        }
        set(0);
        setCi(0);
        a.tween({ ms: 1500, ease: a.ease.out, onUpdate: set });
      },
      leave() {},
    };
  },
});
