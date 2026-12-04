// SPDX-License-Identifier: GPL-3.0-or-later
// The backup slides (T-091), after the close, reached by End or by number: the model's limits in
// detail, what is real and what is simplified, and the fit to the 2017 scar. Each point is a card.
(function () {
  function cards(id, keys, icons) {
    Deck.slide({
      id,
      builds: 1,
      mount(el, ctx) {
        const { lib } = ctx;
        const t = ctx.copy.text;
        el.classList.add('k-slide');
        lib.kit.head(el, { eyebrow: t.kicker, title: ctx.copy.title });
        const grid = document.createElement('div');
        grid.className = `bk-grid n${keys.length}`;
        keys.forEach((k, i) => {
          const card = document.createElement('div');
          card.className = 'k-card is-flow bk-card';
          card.innerHTML = `${lib.kit.icon(icons[i], i === keys.length - 1)}<p class="k-text"></p>`;
          card.querySelector('p').textContent = t[k];
          grid.appendChild(card);
        });
        el.appendChild(grid);
        return { show() {}, leave() {} };
      },
    });
  }
  cards('b1', ['i1', 'i2', 'i3', 'i4', 'i5', 'i6'], ['layers', 'wind', 'clock', 'flame', 'fuel', 'warn']);
  cards('b3', ['i1', 'i2', 'i3', 'i4'], ['target', 'gpu', 'layers', 'warn']);

  Deck.slide({
    id: 'b2',
    builds: 1,
    mount(el, ctx) {
      const { lib } = ctx;
      const t = ctx.copy.text;
      el.classList.add('k-slide');
      lib.kit.head(el, { eyebrow: t.kicker, title: ctx.copy.title });
      el.insertAdjacentHTML(
        'beforeend',
        `<div class="bk-two">
           <section class="k-card is-flow bk-real"><p class="k-kicker"></p><ul class="bk-list real"></ul></section>
           <section class="k-card is-flow bk-simple"><p class="k-kicker"></p><ul class="bk-list simple"></ul></section>
         </div>`,
      );
      el.querySelector('.bk-real .k-kicker').textContent = t.hReal;
      el.querySelector('.bk-simple .k-kicker').textContent = t.hSimple;
      for (const [cls, p, ic] of [['real', 'r', 'check'], ['simple', 's', 'layers']]) {
        for (const i of [1, 2, 3, 4, 5]) {
          const li = document.createElement('li');
          li.innerHTML = `${lib.kit.icon(ic, cls === 'simple')}<span class="k-text"></span>`;
          li.querySelector('.k-text').textContent = t[`${p}${i}`];
          el.querySelector(`.${cls}`).appendChild(li);
        }
      }
      return { show() {}, leave() {} };
    },
  });
})();
