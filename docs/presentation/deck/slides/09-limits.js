// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 9, limits and what comes next (T-091): said before the jury asks.
Deck.slide({
  id: 'limits',
  builds: 2,
  mount(el, ctx) {
    const t = ctx.copy.text;
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="text-slide">
         <h1 class="title"></h1>
         <div class="columns">
           <section><h2 class="lead"></h2><ul class="lead list limits"></ul></section>
           <section data-beat="1"><h2 class="lead"></h2><ul class="lead list next"></ul></section>
         </div>
       </div>`,
    );
    el.querySelector('.title').textContent = ctx.copy.title;
    const h = el.querySelectorAll('h2');
    h[0].textContent = t.hLimits;
    h[1].textContent = t.hNext;
    const fill = (ul, keys) => keys.forEach((k) => {
      const li = document.createElement('li');
      li.textContent = t[k];
      ul.appendChild(li);
    });
    fill(el.querySelector('.limits'), ['i1', 'i2', 'i3', 'i4', 'i5']);
    fill(el.querySelector('.next'), ['x1', 'x2', 'x3', 'x4']);
    return {
      show(build) {
        Deck.beats(el, build);
      },
      leave() {},
    };
  },
});
