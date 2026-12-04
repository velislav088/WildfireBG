// SPDX-License-Identifier: GPL-3.0-or-later
// The shared kit of the deck's slides: the header, the story strip, the icons and small helpers, so
// every slide speaks the language of the distributed-system slide.
(function (root) {
  'use strict';

  const ICONS = {
    wind: '<path d="M3 8h11a3 3 0 1 0-3-3"/><path d="M3 12h16a3 3 0 1 1-3 3"/><path d="M3 16h7"/>',
    slope: '<path d="M2 20 9 8l4 6 3-4 6 10z"/><path d="M14.5 6.5 17 4l2.5 2.5"/>',
    fuel: '<path d="M12 3 6 12h3l-4 6h14l-4-6h3z"/><path d="M12 18v3"/>',
    grid: '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M9 3v18M15 3v18M3 9h18M3 15h18"/>',
    flame: '<path d="M12 21c4 0 7-2.7 7-7 0-4-3-6-4-10-2 2-3 4-3 6-1-1-2-2-2-4-3 3-5 5.5-5 8.5 0 4 3 6.5 7 6.5z"/>',
    dice: '<rect x="3" y="3" width="18" height="18" rx="4"/><circle cx="8.5" cy="8.5" r="1.2"/><circle cx="15.5" cy="15.5" r="1.2"/><circle cx="12" cy="12" r="1.2"/>',
    layers: '<path d="m12 3 9 5-9 5-9-5z"/><path d="m3 13 9 5 9-5"/>',
    cpu: '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
    gpu: '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="9" cy="12" r="3"/><circle cx="16" cy="12" r="2"/><path d="M5 18v3M19 18v3"/>',
    check: '<path d="m4 12 5 5L20 6"/>',
    shield: '<path d="M12 3 4 6v6c0 4.5 3.4 8 8 9 4.6-1 8-4.5 8-9V6z"/><path d="m9 12 2 2 4-4"/>',
    book: '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 21V5M8 7h7"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18"/>',
    db: '<ellipse cx="12" cy="5.5" rx="8" ry="2.5"/><path d="M4 5.5v13c0 1.4 3.6 2.5 8 2.5s8-1.1 8-2.5v-13"/><path d="M4 12c0 1.4 3.6 2.5 8 2.5s8-1.1 8-2.5"/>',
    code: '<path d="m8 7-5 5 5 5M16 7l5 5-5 5M14 4l-4 16"/>',
    box: '<path d="m12 3 8 4.5v9L12 21l-8-4.5v-9z"/><path d="m4 7.5 8 4.5 8-4.5M12 12v9"/>',
    satellite: '<path d="m7 10 3-3 7 7-3 3z"/><path d="m4 7 3-3 3 3-3 3zM14 17l3-3 3 3-3 3z"/><path d="M5 19a4 4 0 0 0 4-4"/>',
    target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/>',
    arrow: '<path d="M4 12h15M14 6l6 6-6 6"/>',
    warn: '<path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17v.5"/>',
    play: '<circle cx="12" cy="12" r="9"/><path d="m10 8 6 4-6 4z"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-7 8-7s8 3 8 7"/>',
    school: '<path d="m2 9 10-5 10 5-10 5z"/><path d="M6 11v5c0 1.7 2.7 3 6 3s6-1.3 6-3v-5"/><path d="M22 9v6"/>',
    trophy: '<path d="M8 4h8v5a4 4 0 0 1-8 0z"/><path d="M8 6H5a3 3 0 0 0 3 4M16 6h3a3 3 0 0 1-3 4M12 13v4M8 21h8"/>',
    pin: '<path d="M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
  };

  function icon(name, ember = false) {
    return `<span class="k-icon${ember ? ' is-ember' : ''}" aria-hidden="true"><svg viewBox="0 0 24 24">${ICONS[name] || ''}</svg></span>`;
  }

  // The header: an eyebrow, the title and a lead, filled with textContent.
  function head(el, { eyebrow, title, lead, cls = '' }) {
    const h = document.createElement('header');
    h.className = `k-head ${cls}`.trim();
    h.innerHTML = '<p class="k-eyebrow"></p><h1 class="title"></h1><p class="lead"></p>';
    h.querySelector('.k-eyebrow').textContent = eyebrow || '';
    h.querySelector('.title').textContent = title || '';
    if (lead) h.querySelector('.lead').textContent = lead;
    else h.querySelector('.lead').remove();
    if (!eyebrow) h.querySelector('.k-eyebrow').remove();
    el.appendChild(h);
    return h;
  }

  // The story strip: [{title, text}] → <ol class="k-steps">.
  function steps(parent, items, { column = false } = {}) {
    const ol = document.createElement('ol');
    ol.className = `k-steps${column ? ' is-column' : ''}`;
    ol.style.setProperty('--n', String(items.length));
    items.forEach((it, i) => {
      const li = document.createElement('li');
      li.innerHTML = `<span class="n">${i + 1}</span><strong></strong><p></p>`;
      li.querySelector('strong').textContent = it.title;
      li.querySelector('p').textContent = it.text;
      ol.appendChild(li);
    });
    parent.appendChild(ol);
    return ol;
  }

  // Marks step k as now, the ones before as done; k < 0 marks none, k >= n marks all done.
  function setSteps(ol, k) {
    Array.from(ol.children).forEach((li, i) => {
      li.classList.toggle('is-done', i < k);
      li.classList.toggle('is-now', i === k);
    });
  }

  function chips(parent, labels, cls = 'k-chips') {
    const ul = document.createElement('ul');
    ul.className = cls;
    for (const l of labels) {
      const li = document.createElement('li');
      li.className = 'k-chip';
      li.textContent = l;
      ul.appendChild(li);
    }
    parent.appendChild(ul);
    return ul;
  }

  root.Deck = root.Deck || {};
  root.Deck.lib = root.Deck.lib || {};
  root.Deck.lib.kit = { icon, head, steps, setSteps, chips };
})(globalThis);
