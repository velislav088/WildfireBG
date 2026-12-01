// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 8, engineering (T-091): the four test counts of report section 8 count up, then the
// security measures and the standards. The implementation criterion (35 points) names version
// control and automated testing; this slide is where the jury sees both.
Deck.slide({
  id: 'engineering',
  builds: 2,
  mount(el, ctx) {
    const { lib, copy } = ctx;
    const t = copy.text;
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="text-slide">
         <h1 class="title"></h1>
         <div class="counts">
           ${[1, 2, 3, 4].map((i) => `<div class="count"><p class="hero number c${i}">0</p><p class="body l${i}"></p></div>`).join('')}
         </div>
         <p class="caption e-tests"></p>
         <div class="columns" data-beat="1">
           <section><h2 class="lead h-sec"></h2><ul class="body list sec"></ul></section>
           <section><h2 class="lead h-std"></h2><ul class="chips std"></ul></section>
         </div>
       </div>`,
    );
    const q = (s) => el.querySelector(s);
    q('.title').textContent = copy.title;
    for (const i of [1, 2, 3, 4]) q(`.l${i}`).textContent = t[`l${i}`];
    q('.e-tests').textContent = t.tests;
    q('.h-sec').textContent = t.hSec;
    q('.h-std').textContent = t.hStd;
    for (const k of ['sec1', 'sec2', 'sec3']) q('.sec').insertAdjacentHTML('beforeend', '<li></li>');
    ['sec1', 'sec2', 'sec3'].forEach((k, i) => (q('.sec').children[i].textContent = t[k]));
    ['std1', 'std2', 'std3', 'std4', 'std5'].forEach((k) => {
      const li = document.createElement('li');
      li.textContent = t[k];
      q('.std').appendChild(li);
    });
    const N = [1, 2, 3, 4].map((i) => Number(t[`n${i}`]));
    const set = (k) => N.forEach((n, i) => (q(`.c${i + 1}`).textContent = lib.format.bg(Math.round(n * k))));

    return {
      show(build, { instant }) {
        Deck.beats(el, build);
        if (instant || build > 0) return set(1);
        set(0);
        lib.anim.tween({ ms: 1500, ease: lib.anim.ease.out, onUpdate: set });
      },
      leave() {},
    };
  },
});
