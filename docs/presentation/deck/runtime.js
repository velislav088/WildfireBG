// SPDX-License-Identifier: GPL-3.0-or-later
// The motion deck's runtime (T-091): the stage, the slides and their builds, the keys, the theme.
//
// A slide registers itself with Deck.slide({ id, builds, mount(el, ctx) }). mount returns
// { show(build, { instant }), leave(), onTheme() }. show(b, { instant: true }) must reach build b's
// final frame at once; show(b, { instant: false }) animates build b's beat from build b - 1.
// Slides appear in the order of copy.bg.json; an id without a slide file gets a title-only slide.
(function (root) {
  'use strict';

  const Deck = (root.Deck = root.Deck || {});
  Deck.lib = Deck.lib || {};
  Deck.defs = Deck.defs || {};
  Deck.slides = [];
  Deck.data = {};
  Deck.isReady = false;
  Deck.reduced = false;

  Deck.slide = function (def) {
    Deck.defs[def.id] = def;
  };

  const TYPES = { f32: Float32Array, u16: Uint16Array, i16: Int16Array, u8: Uint8Array };
  let current = { slide: 0, build: 0 };
  let digits = '';

  function storage(action, value) {
    try {
      if (action === 'get') return root.localStorage.getItem('deck-theme');
      root.localStorage.setItem('deck-theme', value);
    } catch {
      return null;
    }
    return null;
  }

  async function gunzip(base64) {
    const bytes = Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
    return new Response(stream).arrayBuffer();
  }

  async function loadData() {
    const scripts = document.querySelectorAll('script[id^="data:"]');
    await Promise.all(
      Array.from(scripts, async (el) => {
        const name = el.id.slice(5);
        const buffer = await gunzip(el.textContent.trim());
        const ext = name.split('.').pop();
        Deck.data[name] = ext === 'json' ? JSON.parse(new TextDecoder().decode(buffer)) : new TYPES[ext](buffer);
      }),
    );
    Deck.meta = Deck.data['meta.json'] || {};
  }

  Deck.theme = function () {
    const forced = document.documentElement.dataset.theme;
    if (forced) return forced;
    return root.matchMedia && root.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  };

  // The first relief of a theme costs a WebGL set-up and a read-back: pay it while nothing moves.
  function warmTerrain() {
    const idle = root.requestIdleCallback || ((fn) => setTimeout(fn, 0));
    idle(() => {
      if (Deck.lib.terrain && Deck.meta && Deck.data['elevation.f32']) Deck.lib.terrain.bitmap({});
    });
  }

  Deck.setTheme = function (theme) {
    document.documentElement.dataset.theme = theme;
    storage('set', theme);
    warmTerrain();
    for (const s of Deck.slides) if (s.instance && s.instance.onTheme) s.instance.onTheme();
  };

  Deck.loops = function () {
    return Deck.lib.anim ? Deck.lib.anim.active() : 0;
  };

  Deck.state = function () {
    return { slide: current.slide, build: current.build, theme: Deck.theme(), loops: Deck.loops() };
  };

  function cancelAll() {
    if (Deck.lib.anim) Deck.lib.anim.cancelAll();
  }

  function writeHash() {
    try {
      root.history.replaceState(null, '', `#/${current.slide + 1}.${current.build + 1}`);
    } catch {
      /* a sandboxed frame may refuse; the deck still works */
    }
  }

  function notify() {
    writeHash();
    if (Deck.onChange) Deck.onChange(Deck.state());
  }

  // Shows (slide, build). From the previous build of the same slide it animates; anything else jumps.
  Deck.go = function (slide, build, opts = {}) {
    const n = Deck.slides.length;
    slide = Math.max(0, Math.min(n - 1, slide));
    const target = Deck.slides[slide];
    build = Math.max(0, Math.min(target.builds - 1, build));
    cancelAll();
    const sameSlide = slide === current.slide;
    const stepForward = sameSlide && build === current.build + 1;
    const freshStart = !sameSlide && build === 0;
    const animate = !Deck.reduced && opts.instant !== true && (stepForward || freshStart || opts.instant === false);
    if (!sameSlide) {
      const old = Deck.slides[current.slide];
      old.el.classList.remove('is-current');
      if (old.instance && old.instance.leave) old.instance.leave();
    }
    target.el.classList.add('is-current');
    current = { slide, build };
    if (animate && build > 0 && !stepForward) target.instance.show(build - 1, { instant: true });
    target.instance.show(build, { instant: !animate });
    notify();
  };

  Deck.next = function () {
    const s = Deck.slides[current.slide];
    if (current.build < s.builds - 1) Deck.go(current.slide, current.build + 1);
    else if (current.slide < Deck.slides.length - 1) Deck.go(current.slide + 1, 0);
  };

  Deck.prev = function () {
    if (current.build > 0) Deck.go(current.slide, current.build - 1, { instant: true });
    else if (current.slide > 0) {
      const p = Deck.slides[current.slide - 1];
      Deck.go(current.slide - 1, p.builds - 1, { instant: true });
    }
  };

  Deck.replay = function () {
    const s = Deck.slides[current.slide];
    cancelAll();
    if (current.build === 0) {
      if (s.instance.leave) s.instance.leave();
      s.instance.show(0, { instant: Deck.reduced });
    } else {
      s.instance.show(current.build - 1, { instant: true });
      s.instance.show(current.build, { instant: Deck.reduced });
    }
  };

  // Beats: elements with data-beat="n" are visible from build n on.
  Deck.beats = function (el, build) {
    for (const b of el.querySelectorAll('[data-beat]')) {
      b.classList.toggle('is-hidden', Number(b.dataset.beat) > build);
    }
    // data-only="n": visible during build n only (one block replaces another in the same place).
    for (const b of el.querySelectorAll('[data-only]')) {
      b.classList.toggle('is-hidden', Number(b.dataset.only) !== build);
    }
  };

  function fit() {
    const stage = document.getElementById('stage');
    const scale = Math.min(root.innerWidth / 1920, root.innerHeight / 1080);
    const x = (root.innerWidth - 1920 * scale) / 2;
    const y = (root.innerHeight - 1080 * scale) / 2;
    stage.style.transform = `translate(${x}px, ${y}px) scale(${scale})`;
  }

  function toggleFullscreen() {
    try {
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      else {
        const p = document.documentElement.requestFullscreen();
        if (p && p.catch) p.catch(() => {});
      }
    } catch {
      /* fullscreen is not allowed here */
    }
  }

  function overlayOpen() {
    return document.querySelector('.overlay.is-open');
  }

  function onKey(e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const k = e.key;
    // Esc closes an overlay even while one of its controls has focus.
    if (k === 'Escape' && overlayOpen() && Deck.closeOverlays) {
      Deck.closeOverlays();
      return;
    }
    if (e.target && e.target.closest && e.target.closest('input, select, textarea')) return;
    if (overlayOpen()) {
      if (k === 'Escape' && Deck.closeOverlays) Deck.closeOverlays();
      return;
    }
    if (/^[0-9]$/.test(k)) {
      digits += k;
      return;
    }
    if (k === 'Enter' && digits) {
      Deck.go(Number(digits) - 1, 0, { instant: true });
      digits = '';
      return;
    }
    digits = '';
    const blank = document.getElementById('blank');
    if (['ArrowRight', 'ArrowDown', ' ', 'PageDown', 'Enter'].includes(k)) Deck.next();
    else if (['ArrowLeft', 'ArrowUp', 'PageUp', 'Backspace'].includes(k)) Deck.prev();
    else if (k === 'Home') Deck.go(0, 0, { instant: true });
    else if (k === 'End') Deck.go(Deck.slides.length - 1, 0, { instant: true });
    else if (k === 't' || k === 'T') Deck.setTheme(Deck.theme() === 'dark' ? 'light' : 'dark');
    else if (k === 'f' || k === 'F') toggleFullscreen();
    else if (k === 'b' || k === 'B' || k === '.') blank.hidden = !blank.hidden;
    else if (k === 'r' || k === 'R') Deck.replay();
    else if ((k === 's' || k === 'S') && Deck.speaker) Deck.speaker.open();
    else if ((k === 'd' || k === 'D') && Deck.sim) Deck.sim.open();
    else return;
    e.preventDefault();
  }

  function placeholder(id) {
    return {
      id,
      builds: 1,
      mount(el, ctx) {
        el.innerHTML = '<div class="panel"><h1 class="title"></h1></div>';
        el.querySelector('.title').textContent = ctx.copy.title;
        return { show() {} };
      },
    };
  }

  Deck.perf = {
    frames: [],
    running: false,
    start() {
      this.frames = [];
      this.running = true;
      const tick = (t) => {
        if (!this.running) return;
        this.frames.push(t);
        requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    },
    stop() {
      this.running = false;
      const f = this.frames;
      if (f.length < 2) return { ms: 0, fps: 0 };
      let worst = Infinity;
      // The slowest 500 ms window: a dropped stretch matters more than the average.
      for (let i = 0, j = 0; i < f.length; i++) {
        while (f[i] - f[j] > 500) j++;
        if (f[i] - f[0] >= 500) worst = Math.min(worst, ((i - j) * 1000) / (f[i] - f[j]));
      }
      const ms = f[f.length - 1] - f[0];
      return { ms, fps: Number.isFinite(worst) ? worst : ((f.length - 1) * 1000) / ms };
    },
  };

  async function start() {
    const copy = JSON.parse(document.getElementById('copy').textContent);
    Deck.copy = copy;
    const saved = storage('get');
    if (saved === 'light' || saved === 'dark') document.documentElement.dataset.theme = saved;
    const motion = root.matchMedia ? root.matchMedia('(prefers-reduced-motion: reduce)') : null;
    Deck.reduced = !!(motion && motion.matches);
    await loadData();
    const stage = document.getElementById('stage');
    copy.slides.forEach((c, index) => {
      const def = Deck.defs[c.id] || placeholder(c.id);
      const el = document.createElement('section');
      el.className = 'slide';
      el.dataset.id = c.id;
      el.setAttribute('aria-label', c.title);
      stage.appendChild(el);
      const ctx = { copy: c, data: Deck.data, meta: Deck.meta, lib: Deck.lib, deck: Deck, index };
      const instance = def.mount(el, ctx);
      // Footnotes: where the slide's numbers come from.
      if (Array.isArray(c.foot) && c.foot.length) {
        const ol = document.createElement('ol');
        ol.className = 'footnotes';
        for (const f of c.foot) {
          const li = document.createElement('li');
          li.textContent = f;
          ol.appendChild(li);
        }
        el.appendChild(ol);
      }
      if (c.seconds > 0) {
        const folio = document.createElement('div');
        folio.className = 'folio';
        folio.textContent = String(index + 1);
        el.appendChild(folio);
      }
      Deck.slides.push({ id: c.id, builds: def.builds, el, instance });
    });
    fit();
    root.addEventListener('resize', fit);
    root.addEventListener('keydown', onKey);
    // ?print: every slide at its final build, one after another, for the PDF.
    if (/[?&]print(?:[=&]|$)/.test(root.location.search)) {
      document.documentElement.classList.add('print');
      if (/[?&]frames(?:[=&]|$)/.test(root.location.search)) document.documentElement.classList.add('frames');
      document.documentElement.dataset.theme = 'light';
      Deck.reduced = true;
      for (const s of Deck.slides) {
        s.el.classList.add('is-current');
        s.instance.show(s.builds - 1, { instant: true });
        Deck.beats(s.el, s.builds - 1);
      }
      Deck.isReady = true;
      return;
    }
    const m = /^#\/(\d+)\.(\d+)$/.exec(root.location.hash);
    const first = m ? { slide: Number(m[1]) - 1, build: Number(m[2]) - 1 } : { slide: 0, build: 0 };
    current = { slide: Math.max(0, Math.min(first.slide, Deck.slides.length - 1)), build: 0 };
    Deck.go(current.slide, first.build, { instant: !!m });
    warmTerrain();
    Deck.isReady = true;
  }

  Deck.start = start;
  if (typeof module !== 'undefined') module.exports = Deck;
})(globalThis);
