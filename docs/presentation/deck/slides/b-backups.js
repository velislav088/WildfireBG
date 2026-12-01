// SPDX-License-Identifier: GPL-3.0-or-later
// The backup slides (T-091), after the close, reached by End or by number: the model's limits in
// detail, what is real and what is simplified, and the fit to the 2017 scar.
(function () {
  function list(id, keys) {
    Deck.slide({
      id,
      builds: 1,
      mount(el, ctx) {
        const t = ctx.copy.text;
        el.insertAdjacentHTML('beforeend', '<div class="text-slide"><h1 class="title"></h1><ul class="lead list"></ul></div>');
        el.querySelector('.title').textContent = ctx.copy.title;
        const ul = el.querySelector('ul');
        for (const k of keys) {
          const li = document.createElement('li');
          li.textContent = t[k];
          ul.appendChild(li);
        }
        return { show() {}, leave() {} };
      },
    });
  }
  list('b1', ['i1', 'i2', 'i3', 'i4', 'i5', 'i6']);
  list('b3', ['i1', 'i2', 'i3', 'i4']);

  Deck.slide({
    id: 'b2',
    builds: 1,
    mount(el, ctx) {
      const t = ctx.copy.text;
      el.insertAdjacentHTML(
        'beforeend',
        `<div class="text-slide"><h1 class="title"></h1>
           <div class="columns">
             <section><h2 class="lead"></h2><ul class="body list real"></ul></section>
             <section><h2 class="lead"></h2><ul class="body list simple"></ul></section>
           </div></div>`,
      );
      el.querySelector('.title').textContent = ctx.copy.title;
      const h = el.querySelectorAll('h2');
      h[0].textContent = t.hReal;
      h[1].textContent = t.hSimple;
      for (const [cls, p] of [['real', 'r'], ['simple', 's']]) {
        for (const i of [1, 2, 3, 4, 5]) {
          const li = document.createElement('li');
          li.textContent = t[`${p}${i}`];
          el.querySelector(`.${cls}`).appendChild(li);
        }
      }
      return { show() {}, leave() {} };
    },
  });
})();
