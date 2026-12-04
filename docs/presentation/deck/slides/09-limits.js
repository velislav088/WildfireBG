// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 9, limits and what comes next (T-091): said before the jury asks. Each limit sits in a row
// with the step that answers it; the answers arrive on the second build.
Deck.slide({
  id: 'limits',
  builds: 2,
  mount(el, ctx) {
    const { lib } = ctx;
    const t = ctx.copy.text;
    const kit = lib.kit;
    el.classList.add('k-slide');
    kit.head(el, { eyebrow: t.kicker, title: ctx.copy.title, lead: t.lead });
    // Limit → next step; the last limit has no step, it is the frame of the whole project.
    const PAIRS = [['i1', 'x1', 'target'], ['i2', 'x2', 'wind'], ['i3', 'x3', 'flame'], ['i4', 'x4', 'fuel'], ['i5', null, 'warn']];
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="lim-cols"><p class="k-name lh0"></p><span></span><p class="k-name lh1" data-beat="1"></p></div>
       <ol class="lim-rows">
         ${PAIRS.map(([, x, ic], i) => `<li class="${x ? '' : 'is-frame'}">
            <div class="k-card is-flow lim-i">${kit.icon(ic, !x)}<span class="k-text i"></span></div>
            ${x ? `<span class="lim-arrow" data-beat="1"><svg viewBox="0 0 24 24"><path d="M4 12h15M14 6l6 6-6 6"/></svg></span>
            <div class="k-card is-flow lim-x" data-beat="1">${kit.icon('check')}<span class="k-text x"></span></div>` : ''}
          </li>`).join('')}
       </ol>`,
    );
    el.querySelector('.lh0').textContent = t.hLimits;
    el.querySelector('.lh1').textContent = t.hNext;
    el.querySelectorAll('.lim-rows li').forEach((li, i) => {
      const [k, x] = PAIRS[i];
      li.querySelector('.i').textContent = t[k];
      if (x) li.querySelector('.x').textContent = t[x];
    });
    const rows = Array.from(el.querySelectorAll('.lim-rows li'));
    return {
      show(build, { instant }) {
        Deck.beats(el, build);
        rows.forEach((r, i) => r.style.setProperty('--d', instant ? '0ms' : `${i * 110}ms`));
      },
      leave() {},
    };
  },
});
