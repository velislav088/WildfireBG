// SPDX-License-Identifier: GPL-3.0-or-later
// The speaker view (T-091): key S opens a second window for the laptop's own screen while the
// projector shows the deck. It shows the current slide's notes, the next slide's title and the time
// against the talk's budget (the sum of "seconds" in copy.bg.json) and the slide's own budget.
//
// The window is an about:blank page of the deck's own origin (this works from file:), so the deck
// draws it directly and listens to its keys: no second copy of the deck, nothing to keep in sync.
(function (root) {
  'use strict';
  const Deck = root.Deck;
  let win = null;
  let started = null;
  let slideStarted = null;
  let timer = null;

  const CSS = `
    :root { color-scheme: light dark; }
    body { margin: 0; font-family: var(--font); background: var(--paper); color: var(--ink);
      font-variant-numeric: tabular-nums; }
    main { display: grid; grid-template-columns: 2fr 1fr; gap: 32px; padding: 32px; height: 100vh;
      box-sizing: border-box; }
    .notes { font-size: 30px; line-height: 1.45; overflow: auto; }
    .notes h1 { font-size: 22px; color: var(--ink-3); font-weight: 600; margin: 0 0 12px; }
    aside { display: grid; align-content: start; gap: 24px; }
    .clock { font-size: 72px; font-weight: 700; letter-spacing: -0.02em; }
    .clock.over { color: var(--error); }
    .label { font-size: 18px; color: var(--ink-3); }
    .next { font-size: 26px; }
    .slide-time { font-size: 32px; }
    .slide-time.over { color: var(--error); }
    button { font: inherit; font-size: 20px; min-height: 48px; padding: 0 20px; border-radius: 12px;
      border: 0; background: var(--fill); color: var(--ink); }
    .keys { font-size: 18px; color: var(--ink-3); line-height: 1.6; }`;

  function mmss(ms) {
    const s = Math.max(0, Math.round(ms / 1000));
    return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
  }

  function budget() {
    return Deck.copy.slides.reduce((n, s) => n + (s.seconds || 0), 0) * 1000;
  }

  function render() {
    if (!win || win.closed) return;
    const d = win.document;
    const st = Deck.state();
    const slide = Deck.copy.slides[st.slide];
    const next = Deck.copy.slides[st.slide + 1];
    const root = d.querySelector('[data-speaker]');
    root.dataset.slide = String(st.slide);
    root.dataset.build = String(st.build);
    d.documentElement.dataset.theme = Deck.theme();
    d.querySelector('.notes h1').textContent = `${st.slide + 1}. ${slide.title}  (${st.build + 1} / ${Deck.slides[st.slide].builds})`;
    d.querySelector('.notes p').textContent = slide.notes;
    d.querySelector('.next').textContent = next ? next.title : '';
    tick();
  }

  function tick() {
    if (!win || win.closed) {
      clearInterval(timer);
      timer = null;
      return;
    }
    const d = win.document;
    const now = Date.now();
    const total = now - started;
    const clock = d.querySelector('.clock');
    clock.textContent = `${mmss(total)} / ${mmss(budget())}`;
    clock.classList.toggle('over', total > budget());
    const st = Deck.state();
    const own = (Deck.copy.slides[st.slide].seconds || 0) * 1000;
    const spent = now - slideStarted;
    const el = d.querySelector('.slide-time');
    el.textContent = own ? `${mmss(spent)} / ${mmss(own)}` : mmss(spent);
    el.classList.toggle('over', own > 0 && spent > own);
  }

  function open() {
    try {
      if (win && !win.closed) {
        win.focus();
        return;
      }
      win = root.open('', 'deck-speaker', 'popup,width=1280,height=800');
    } catch {
      win = null;
    }
    if (!win) return;
    try {
      void win.document.body;
    } catch {
      // The window belongs to an earlier load of the deck: a page opened from a file gets a new
      // origin on every reload, so this one cannot reach it. Close it and open a fresh one
      // (S is a key press, so the browser allows the new window).
      try {
        win.close();
        win = root.open('', `deck-speaker-${Date.now()}`, 'popup,width=1280,height=800');
        void win.document.body;
      } catch {
        win = null;
      }
      if (!win) return;
    }
    fill(win);
  }

  function fill(w) {
    win = w;
    // An about:blank window already has its document; it is filled in place.
    const d = win.document;
    d.documentElement.lang = 'bg';
    d.head.replaceChildren();
    d.body.replaceChildren();
    d.title = `${Deck.copy.slides[0].title}: бележки`;
    const tokens = Array.from(document.querySelectorAll('style')).map((s) => s.textContent).join('\n');
    const style = d.createElement('style');
    style.textContent = `${tokens}\n${CSS}\nhtml, body { overflow: auto; }`;
    d.head.appendChild(style);
    d.body.innerHTML = `
      <main data-speaker>
        <section class="notes"><h1></h1><p></p></section>
        <aside>
          <div><div class="label">общо</div><div class="clock"></div></div>
          <div><div class="label">този слайд</div><div class="slide-time"></div></div>
          <div><div class="label">следва</div><div class="next"></div></div>
          <button type="button" class="reset">Нулирай часовника</button>
          <div class="keys">← →, интервал: напред и назад<br>T: тема<br>B: черен екран<br>D (в презентацията): симулация</div>
        </aside>
      </main>`;
    d.querySelector('.reset').addEventListener('click', () => {
      started = slideStarted = Date.now();
      tick();
    });
    attach(win);
    win.eval(WATCH);
    if (!started) started = slideStarted = Date.now();
    clearInterval(timer);
    timer = setInterval(tick, 500);
    render();
  }

  // The window outlives a reload of the deck. A small watcher inside it notices the new deck and asks
  // it to take the window over; the key listener of the old page is replaced, not stacked.
  const WATCH = `setInterval(() => {
    const D = window.opener && !window.opener.closed && window.opener.Deck;
    if (D && D.isReady && D.speaker && D !== window.__deck) { window.__deck = D; D.speaker.adopt(window); }
  }, 500);`;

  function attach(w) {
    if (w.__deckKey) w.removeEventListener('keydown', w.__deckKey);
    w.__deck = Deck;
    w.__deckKey = (e) => {
      const k = e.key;
      if (document.querySelector('.overlay.is-open')) {
        if (k === 'Escape' && Deck.closeOverlays) Deck.closeOverlays();
        e.preventDefault();
        return;
      }
      if (['ArrowRight', 'ArrowDown', ' ', 'PageDown'].includes(k)) Deck.next();
      else if (['ArrowLeft', 'ArrowUp', 'PageUp'].includes(k)) Deck.prev();
      else if (k === 't' || k === 'T') Deck.setTheme(Deck.theme() === 'dark' ? 'light' : 'dark');
      else if (k === 'b' || k === 'B') {
        const blank = document.getElementById('blank');
        blank.hidden = !blank.hidden;
      } else return;
      e.preventDefault();
    };
    w.addEventListener('keydown', w.__deckKey);
  }

  function adopt(w) {
    if (!w || w.closed || !w.document.querySelector('[data-speaker]')) return;
    win = w;
    attach(w);
    started = slideStarted = Date.now();
    clearInterval(timer);
    timer = setInterval(tick, 500);
    render();
  }

  let last = null;
  const previous = Deck.onChange;
  Deck.onChange = function (st) {
    if (previous) previous(st);
    if (!last || last.slide !== st.slide) slideStarted = Date.now();
    last = st;
    render();
  };
  const setTheme = Deck.setTheme;
  Deck.setTheme = function (t) {
    setTheme(t);
    render();
  };

  Deck.speaker = { open, render, adopt, ticking: () => timer !== null };
})(globalThis);
