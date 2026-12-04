// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 5, the distributed system, redesigned. One run of the Kresna case travels the whole system:
// the web app posts it, the API checks it and answers 202, the run waits as a row of the runs table
// in PostgreSQL, three workers claim rows at once with SELECT ... FOR UPDATE SKIP LOCKED, one worker
// dies and its row comes back when the 45 s lease runs out, and the finished run's map blooms in the
// browser. Facts are the API's defaults (wildfirebg_api/settings.py, queue.py): lease 45 s, heartbeat
// every lease / 3, at most 3 attempts; the map is the engine's Kresna equivalence result.
Deck.slide({
  id: 'system',
  builds: 5,
  mount(el, ctx) {
    const { lib, data, meta, copy } = ctx;
    const t = copy.text;
    const ROWS = [
      { id: 'b09a', key: 'r1' },
      { id: 'e44d', key: 'r2' },
      { id: '7c1e', key: 'r3', ours: true },
    ];
    const WORKERS = [
      { name: 'gpu-1', dev: t.gpu },
      { name: 'cpu-1', dev: t.cpu },
      { name: 'gpu-2', dev: t.gpu },
    ];
    const ECG = 'M0 17 H40 L48 17 L54 4 L62 30 L68 17 H126 H166 L174 17 L180 4 L188 30 L194 17 H252';
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="sys-head">
         <p class="k-eyebrow s-kick"></p>
         <h1 class="title"></h1>
         <p class="lead s-lead"></p>
       </div>
       <ul class="sys-props">
         <li data-k="1"></li><li data-k="2"></li><li data-k="3"></li>
       </ul>
       <svg class="layer sys-wires" viewBox="0 0 1920 1080" aria-hidden="true">
         <defs>
           <filter id="sys-glow" x="-200%" y="-200%" width="500%" height="500%">
             <feGaussianBlur stdDeviation="7" />
           </filter>
         </defs>
         <g class="wires"></g>
         <g class="packets"></g>
       </svg>
       <section class="sys-card sys-web">
         <div class="sys-bar"><i></i><i></i><i></i><span class="sys-url mono"></span></div>
         <div class="sys-map">
           <div class="sys-ign"><span></span></div>
           <div class="sys-scan"></div>
         </div>
         <div class="sys-status"><span class="sys-pill mono"></span><span class="caption sys-note"></span></div>
       </section>
       <section class="sys-card sys-api">
         <p class="sys-kicker"></p>
         <p class="sys-name"></p>
         <ol class="sys-checks">
           <li><span class="tick"></span><span></span></li>
           <li><span class="tick"></span><span></span></li>
           <li><span class="tick"></span><span></span></li>
         </ol>
         <p class="sys-stamp mono">202 Accepted</p>
         <ul class="sys-chips mono"><li>OpenAPI</li><li>Idempotency-Key</li></ul>
       </section>
       <section class="sys-card sys-queue">
         <p class="sys-kicker"></p>
         <p class="sys-name"></p>
         <div class="sys-table">
           <div class="sys-tr sys-th caption"><span>id</span><span>state</span><span>worker</span><span class="c-att"></span><span class="c-lease"></span></div>
           ${ROWS.map((r) => `<div class="sys-tr sys-row" data-row="${r.key}">
             <span class="mono c-id">${r.id}</span>
             <span><span class="sys-pill mono"></span></span>
             <span class="mono c-w"></span>
             <span class="mono c-att"></span>
             <span class="c-lease"><span class="lease"><span></span></span><span class="mono lease-s"></span></span>
           </div>`).join('')}
         </div>
         <pre class="sys-sql mono">UPDATE runs SET state = 'running', …
WHERE id = (SELECT id FROM runs
  WHERE state = 'queued'
  ORDER BY created_at, id
  <b>FOR UPDATE SKIP LOCKED</b> LIMIT 1)</pre>
       </section>
       ${WORKERS.map((w, i) => `<section class="sys-card sys-worker" data-w="${i}">
         <div class="sys-wtop"><strong class="mono">${w.name}</strong><span class="sys-dev"></span></div>
         <svg class="ecg" viewBox="0 0 252 34" preserveAspectRatio="none"><g><path d="${ECG}" /><path d="${ECG}" transform="translate(252 0)" /></g><line x1="0" y1="17" x2="252" y2="17" /></svg>
         <div class="sys-prog"><span></span></div>
         <p class="caption sys-wstate"></p>
       </section>`).join('')}
       <ol class="sys-steps">
         <li data-s="1"><span class="n">1</span><strong></strong><p></p></li>
         <li data-s="2"><span class="n">2</span><strong></strong><p></p></li>
         <li data-s="3"><span class="n">3</span><strong></strong><p></p></li>
         <li data-s="4"><span class="n">4</span><strong></strong><p></p></li>
       </ol>`,
    );
    const q = (s) => el.querySelector(s);
    const qa = (s) => Array.from(el.querySelectorAll(s));
    q('.title').textContent = copy.title;
    q('.s-kick').textContent = t.kicker;
    q('.s-lead').textContent = t.lead;
    qa('.sys-props li').forEach((li, i) => (li.textContent = [t.async, t.parallel, t.distributed][i]));
    q('.sys-url').textContent = t.url;
    q('.sys-api .sys-kicker').textContent = t.api;
    q('.sys-api .sys-name').textContent = t.apiSub;
    qa('.sys-checks li span:last-child').forEach((s, i) => (s.textContent = [t.c1, t.c2, t.c3][i]));
    q('.sys-queue .sys-kicker').textContent = t.queue;
    q('.sys-queue .sys-name').textContent = t.queueSub;
    q('.sys-th .c-att').textContent = t.attempt;
    q('.sys-th .c-lease').textContent = t.lease;
    qa('.sys-dev').forEach((s, i) => (s.textContent = WORKERS[i].dev));
    qa('.sys-steps li').forEach((li, i) => {
      li.querySelector('strong').textContent = t[`s${i + 1}`];
      li.querySelector('p').textContent = t[`s${i + 1}d`];
    });

    // ---- The wires and the packets that travel them -------------------------------------------
    const NS = 'http://www.w3.org/2000/svg';
    const make = (name, attrs, parent) => {
      const n = document.createElementNS(NS, name);
      for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
      parent.appendChild(n);
      return n;
    };
    const wiresG = q('.sys-wires .wires');
    const packetsG = q('.sys-wires .packets');
    // Card edges (stage px): web 72-452, API 536-836, queue 920-1440, workers 1548-1848.
    const WY = [338, 510, 682]; // worker centres
    const QY = 510;
    const D = {
      req: 'M452 470 L536 470',
      resp: 'M536 560 L452 560',
      put: 'M836 470 L920 470',
      back: 'M920 560 L836 560',
    };
    WY.forEach((y, i) => {
      D[`claim${i}`] = `M1548 ${y} C1494 ${y} 1494 ${QY} 1440 ${QY}`;
      D[`give${i}`] = `M1440 ${QY} C1494 ${QY} 1494 ${y} 1548 ${y}`;
    });
    const wire = {};
    for (const [k, d] of Object.entries(D)) {
      // A pair of directions shares one drawn wire; the reverse path exists only for packets.
      const drawn = !/^(resp|back|give)/.test(k);
      wire[k] = make('path', { d, class: drawn ? 'wire' : 'route' }, wiresG);
    }
    let anim = lib.anim;
    function fly(key, ms = 520, cls = '') {
      const path = wire[key];
      const len = path.getTotalLength();
      const g = make('g', { class: `packet ${cls}` }, packetsG);
      make('circle', { r: 18, class: 'halo', filter: 'url(#sys-glow)' }, g);
      make('circle', { r: 9, class: 'core' }, g);
      const place = (k) => {
        const p = path.getPointAtLength(len * k);
        g.setAttribute('transform', `translate(${p.x} ${p.y})`);
      };
      place(0);
      return anim.tween({ ms, ease: anim.ease.inOut, onUpdate: place }).then((ok) => {
        g.remove();
        return ok;
      });
    }

    // ---- The result map in the browser: relief, then the probability blooming from ignition -----
    const mapEl = q('.sys-map');
    const MW = 380;
    const MH = 352;
    const relief = document.createElement('canvas');
    relief.width = relief.height = lib.terrain.SIZE;
    const counts = data['equiv_gpu.u16'];
    const eq = meta.equivalence;
    const prob = lib.raster.layer(meta.rows, meta.cols);
    lib.raster.drawProbability(prob, counts, eq.size, 0.95);
    mapEl.prepend(relief, prob.canvas);
    const bb = lib.mapview.bounds(counts);
    const span = Math.max(bb.r1 - bb.r0, bb.c1 - bb.c0) + 40;
    const cx = (bb.c0 + bb.c1) / 2;
    const cy = (bb.r0 + bb.r1) / 2;
    const k = MH / span;
    for (const c of [relief, prob.canvas]) {
      c.style.width = `${meta.cols}px`;
      c.style.height = `${meta.rows}px`;
      c.style.transform = `translate(${MW / 2 - cx * k}px, ${MH / 2 - cy * k}px) scale(${k})`;
    }
    const ign = eq.ignition;
    const ignEl = q('.sys-ign');
    ignEl.style.left = `${MW / 2 + (ign.col - cx) * k}px`;
    ignEl.style.top = `${MH / 2 + (ign.row - cy) * k}px`;
    const R = Math.hypot(Math.max(ign.row - bb.r0, bb.r1 - ign.row), Math.max(ign.col - bb.c0, bb.c1 - ign.col)) + 2;
    let reliefTheme = null;
    function paintRelief() {
      if (reliefTheme === Deck.theme()) return;
      relief.getContext('2d').drawImage(lib.terrain.bitmap({}), 0, 0);
      reliefTheme = Deck.theme();
    }

    // ---- State ----------------------------------------------------------------------------------
    const rowEls = Object.fromEntries(ROWS.map((r) => [r.key, q(`[data-row="${r.key}"]`)]));
    const workerEls = qa('.sys-worker');
    const webStates = { idle: t.idle, queued: 'queued', running: 'running', succeeded: 'succeeded' };
    let S;
    function base() {
      return {
        build: 0,
        checks: 0,
        stamp: 0,
        sql: 0,
        web: 'idle',
        note: t.n0,
        bloom: 0,
        rows: {
          r1: { state: 'queued', w: null, att: 0, lease: 1 },
          r2: { state: 'queued', w: null, att: 0, lease: 1 },
          r3: { state: 'hidden', w: null, att: 0, lease: 1 },
        },
        workers: [
          { alive: 1, run: null, prog: 0 },
          { alive: 1, run: null, prog: 0 },
          { alive: 1, run: null, prog: 0 },
        ],
      };
    }
    function stateAt(build) {
      const s = base();
      s.build = build;
      if (build >= 1) {
        Object.assign(s, { checks: 3, stamp: 1, web: 'queued', note: t.n1 });
        s.rows.r3.state = 'queued';
      }
      if (build >= 2) {
        Object.assign(s, { sql: 1, stamp: 0, web: 'running', note: t.n2 });
        claim(s, 'r1', 2, 0.42);
        claim(s, 'r2', 1, 0.5);
        claim(s, 'r3', 0, 0.46);
      }
      if (build >= 3) {
        s.workers[2] = { alive: 0, run: null, prog: 0 };
        done(s, 'r2', 1);
        s.rows.r1 = { state: 'queued', w: null, att: 1, lease: 1 };
        claim(s, 'r1', 1, 0.3);
        s.workers[0].prog = 0.82;
        s.sql = 0;
      }
      if (build >= 4) {
        done(s, 'r3', 0);
        s.workers[1].prog = 0.64;
        Object.assign(s, { web: 'succeeded', note: t.n4, bloom: 1 });
      }
      return s;
    }
    function claim(s, row, w, prog) {
      const r = s.rows[row];
      Object.assign(r, { state: 'running', w, att: r.att + 1, lease: 1 });
      s.workers[w] = { alive: 1, run: row, prog };
    }
    function done(s, row, w) {
      Object.assign(s.rows[row], { state: 'succeeded', lease: 0 });
      s.workers[w] = { alive: 1, run: null, prog: 0 };
    }

    function render() {
      paintRelief();
      const s = S;
      el.dataset.build = String(s.build);
      qa('.sys-props li').forEach((li) => li.classList.toggle('is-on', Number(li.dataset.k) <= s.build && s.build > 0));
      qa('.sys-props li').forEach((li) => li.classList.toggle('is-now', Number(li.dataset.k) === Math.min(s.build, 3)));
      qa('.sys-checks li').forEach((li, i) => li.classList.toggle('is-ok', i < s.checks));
      q('.sys-stamp').classList.toggle('is-on', s.stamp > 0);
      q('.sys-sql').classList.toggle('is-hot', s.sql > 0);
      const pill = q('.sys-web .sys-pill');
      pill.textContent = webStates[s.web];
      pill.dataset.state = s.web;
      q('.sys-note').textContent = s.note;
      q('.sys-web').classList.toggle('is-running', s.web === 'running');
      prob.canvas.style.clipPath = `circle(${R * s.bloom}px at ${ign.col}px ${ign.row}px)`;
      prob.canvas.style.opacity = s.bloom > 0 ? '1' : '0';
      for (const r of ROWS) {
        const v = s.rows[r.key];
        const row = rowEls[r.key];
        row.classList.toggle('is-hidden', v.state === 'hidden');
        row.classList.toggle('is-ours', !!r.ours);
        const p = row.querySelector('.sys-pill');
        p.textContent = v.state === 'hidden' ? '' : v.state;
        p.dataset.state = v.state;
        row.querySelector('.c-w').textContent = v.w === null ? '—' : WORKERS[v.w].name;
        row.querySelector('.c-att').textContent = v.att ? `${v.att}/3` : '—';
        const leaseOn = v.state === 'running';
        row.querySelector('.c-lease').classList.toggle('is-on', leaseOn);
        row.querySelector('.lease span').style.transform = `scaleX(${leaseOn ? v.lease : 0})`;
        row.querySelector('.lease-s').textContent = leaseOn ? `${Math.ceil(45 * v.lease)} с` : '—';
        row.classList.toggle('is-expiring', leaseOn && v.w !== null && !s.workers[v.w].alive);
      }
      workerEls.forEach((wEl, i) => {
        const w = s.workers[i];
        wEl.classList.toggle('is-dead', !w.alive);
        wEl.classList.toggle('is-busy', !!w.run);
        wEl.querySelector('.sys-prog span').style.transform = `scaleX(${w.prog})`;
        wEl.querySelector('.sys-wstate').textContent = !w.alive
          ? t.gone
          : w.run
            ? `wildfire-sim · ${ROWS.find((r) => r.key === w.run).id} · ${Math.round(w.prog * 100)} %`
            : t.waiting;
      });
      qa('.sys-steps li').forEach((li) => {
        const n = Number(li.dataset.s);
        li.classList.toggle('is-now', n === s.build);
        li.classList.toggle('is-done', n < s.build);
      });
    }
    function frame(build) {
      packetsG.replaceChildren();
      qa('.is-fresh').forEach((n) => n.classList.remove('is-fresh'));
      S = stateAt(build);
      render();
    }
    const tw = (ms, fn, ease) => anim.tween({ ms, ease: ease || anim.ease.out, onUpdate: (v) => { fn(v); render(); } });
    const set = (fn) => () => { fn(); render(); return true; };
    const fresh = (key) => {
      const row = rowEls[key];
      row.classList.remove('is-fresh');
      void row.offsetWidth;
      row.classList.add('is-fresh');
    };

    return {
      show(build, { instant }) {
        anim = lib.anim;
        if (instant || build === 0) return frame(build);
        const a = anim;
        frame(build - 1);
        S.build = build;
        render();
        if (build === 1) {
          a.timeline([
            () => fly('req', 620),
            ...[1, 2, 3].map((n) => () => a.wait(260).then((ok) => { S.checks = n; render(); return ok; })),
            () => fly('put', 560),
            set(() => { S.rows.r3.state = 'queued'; fresh('r3'); }),
            () => a.wait(200),
            () => fly('back', 520),
            set(() => { S.stamp = 1; }),
            () => fly('resp', 560),
            set(() => { S.web = 'queued'; S.note = t.n1; }),
          ]);
        } else if (build === 2) {
          const target = { r1: 2, r2: 1, r3: 0 };
          a.timeline([
            set(() => { S.sql = 1; S.stamp = 0; }),
            () => Promise.all([0, 1, 2].map((i) => fly(`claim${i}`, 640))).then((r) => r.every(Boolean)),
            ...['r1', 'r2', 'r3'].map((key) => () => a.wait(140).then((ok) => {
              const r = S.rows[key];
              Object.assign(r, { state: 'running', w: target[key], att: r.att + 1, lease: 1 });
              fresh(key);
              render();
              return ok;
            })),
            () => Promise.all([0, 1, 2].map((i) => fly(`give${i}`, 560))).then((r) => r.every(Boolean)),
            set(() => {
              for (const key of ['r1', 'r2', 'r3']) S.workers[target[key]] = { alive: 1, run: key, prog: 0 };
              S.web = 'running';
              S.note = t.n2;
            }),
            () => tw(1800, (v) => { S.workers[0].prog = 0.46 * v; S.workers[1].prog = 0.5 * v; S.workers[2].prog = 0.42 * v; }),
          ]);
        } else if (build === 3) {
          a.timeline([
            set(() => { S.sql = 0; }),
            () => tw(700, (v) => { if (v > 0.5) S.workers[2].alive = 0; }),
            // The dead worker sends no heartbeat: its lease runs down while the others' stay full.
            () => Promise.all([
              tw(2600, (v) => { S.rows.r1.lease = 1 - v; }, anim.ease.linear),
              tw(1400, (v) => { S.workers[1].prog = 0.5 + 0.5 * v; S.workers[0].prog = 0.46 + 0.2 * v; }),
            ]).then((r) => r.every(Boolean)),
            set(() => { done(S, 'r2', 1); fresh('r2'); }),
            () => fly('claim1', 480),
            set(() => { S.rows.r1 = { state: 'queued', w: null, att: 1, lease: 1 }; fresh('r1'); }),
            () => a.wait(500),
            () => fly('claim1', 480),
            set(() => { claim(S, 'r1', 1, 0); fresh('r1'); }),
            () => fly('give1', 460),
            () => tw(1200, (v) => { S.workers[1].prog = 0.3 * v; S.workers[0].prog = 0.66 + 0.16 * v; }),
          ]);
        } else {
          a.timeline([
            () => tw(900, (v) => { S.workers[0].prog = 0.82 + 0.18 * v; S.workers[1].prog = 0.3 + 0.34 * v; }),
            () => fly('claim0', 520),
            set(() => { done(S, 'r3', 0); fresh('r3'); }),
            () => fly('back', 480),
            () => fly('resp', 520),
            set(() => { S.web = 'succeeded'; S.note = t.n4; }),
            () => tw(1800, (v) => { S.bloom = v; }, anim.ease.out),
          ]);
        }
      },
      leave() {
        packetsG.replaceChildren();
      },
      onTheme() {
        if (S) render();
      },
    };
  },
});
