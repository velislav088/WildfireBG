// SPDX-License-Identifier: GPL-3.0-or-later
// The technology slide: the languages of the repository as one bar (lines of code, counted in the
// repository), then the four parts of the system with their languages, frameworks and tools, in the
// order a run flows through them, then the tools that check every change.
Deck.slide({
  id: 'stack',
  builds: 3,
  mount(el, ctx) {
    const { lib, copy } = ctx;
    const t = copy.text;
    const kit = lib.kit;
    el.classList.add('k-slide');
    kit.head(el, { eyebrow: t.kicker, title: copy.title, lead: t.lead });
    const split = (s) => String(s || '').split('|').filter(Boolean);

    // The languages, as one bar.
    const langs = split(t.langs).map((s) => {
      const [name, lines, tone] = s.split(':');
      return { name, lines: Number(lines), tone };
    });
    const total = langs.reduce((a, l) => a + l.lines, 0);
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="k-card stack-langs">
         <div class="stack-bar">${langs.map((l) => `<span class="seg tone-${l.tone}" style="flex-grow:${l.lines}"></span>`).join('')}</div>
         <ul class="stack-legend">${langs.map((l) => `<li><i class="tone-${l.tone}"></i><b></b><span class="number"></span></li>`).join('')}</ul>
         <p class="k-name s-src"></p>
       </div>`,
    );
    const q = (s) => el.querySelector(s);
    el.querySelectorAll('.stack-legend li').forEach((li, i) => {
      li.querySelector('b').textContent = langs[i].name;
      li.querySelector('span').textContent = `≈ ${lib.format.bg(Math.round(langs[i].lines / 100) * 100)}`;
    });
    q('.s-src').textContent = t.src;

    // The four parts, in the order a run flows through them.
    const parts = ['web', 'api', 'engine', 'data'];
    const ICON = { web: 'globe', api: 'db', engine: 'gpu', data: 'satellite' };
    const cols = document.createElement('div');
    cols.className = 'stack-cols';
    parts.forEach((p, i) => {
      const card = document.createElement('section');
      card.className = 'k-card is-flow stack-col';
      card.dataset.beat = '1';
      card.style.setProperty('--i', String(i));
      card.innerHTML = `<div class="sc-top">${kit.icon(ICON[p], p === 'engine')}<div><p class="k-kicker"></p><p class="k-name"></p></div></div>
        <ul class="k-chips sc-lang"></ul><ul class="sc-tools"></ul><p class="k-text sc-note"></p>`;
      card.querySelector('.k-kicker').textContent = t[`${p}`];
      card.querySelector('.k-name').textContent = t[`${p}Where`];
      for (const l of split(t[`${p}Lang`])) {
        const li = document.createElement('li');
        li.className = 'k-chip is-on';
        li.textContent = l;
        card.querySelector('.sc-lang').appendChild(li);
      }
      for (const l of split(t[`${p}Tools`])) {
        const li = document.createElement('li');
        const [name, what] = l.split('=');
        li.innerHTML = '<b></b><span></span>';
        li.querySelector('b').textContent = name;
        li.querySelector('span').textContent = what || '';
        card.querySelector('.sc-tools').appendChild(li);
      }
      card.querySelector('.sc-note').textContent = t[`${p}Note`];
      cols.appendChild(card);
      if (i < 2) {
        const arrow = document.createElement('span');
        arrow.className = 'stack-flow';
        arrow.dataset.beat = '1';
        arrow.innerHTML = '<svg viewBox="0 0 24 24"><path d="M4 12h15M14 6l6 6-6 6"/></svg>';
        cols.appendChild(arrow);
      }
    });
    el.appendChild(cols);

    // The tools that check every change.
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="k-card stack-qa" data-beat="2">
         ${kit.icon('shield')}
         <div><p class="k-kicker q-h"></p><p class="k-name q-d"></p></div>
         <ul class="k-chips q-chips"></ul>
       </div>`,
    );
    q('.q-h').textContent = t.qa;
    q('.q-d').textContent = t.qaWhere;
    for (const l of split(t.qaTools)) {
      const li = document.createElement('li');
      li.className = 'k-chip';
      li.textContent = l;
      q('.q-chips').appendChild(li);
    }

    const segs = Array.from(el.querySelectorAll('.stack-bar .seg'));
    function setBar(k) {
      // The segments grow one after another, left to right.
      let acc = 0;
      segs.forEach((s, i) => {
        const share = langs[i].lines / total;
        const local = Math.max(0, Math.min(1, (k - acc) / share));
        acc += share;
        s.style.transform = `scaleX(${local})`;
      });
    }
    const qchips = Array.from(el.querySelectorAll('.q-chips li'));
    function setQa(on) {
      qchips.forEach((c) => c.classList.toggle('is-on', on));
    }

    return {
      show(build, { instant }) {
        Deck.beats(el, build);
        const a = lib.anim;
        if (instant || build > 0) {
          setBar(1);
          setQa(build >= 2);
          if (build === 2 && !instant) {
            setQa(false);
            a.timeline(qchips.map((c) => () => a.wait(90).then((ok) => { if (ok) c.classList.add('is-on'); return ok; })));
          }
          return;
        }
        setBar(0);
        setQa(false);
        a.tween({ ms: 1600, ease: a.ease.inOut, onUpdate: setBar });
      },
      leave() {},
    };
  },
});
