// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 5, the distributed system (T-091), as report section 4.4 describes it: the web app calls the
// REST API; the API queues the run in PostgreSQL; workers claim runs with SELECT ... FOR UPDATE
// SKIP LOCKED and start the engine; a run whose worker disappears returns to the queue when its lock
// deadline passes. Jobs move in the tint; a run in progress is ember, as in the app.
Deck.slide({
  id: 'system',
  builds: 4,
  mount(el, ctx) {
    const { lib, copy } = ctx;
    const t = copy.text;
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="panel system-panel">
         <h1 class="title"></h1>
         <p class="lead s-lead"></p>
         <p class="body s-b0"></p>
         <p class="body s-b1" data-beat="1"></p>
         <p class="body s-b2" data-beat="2"></p>
         <p class="body s-b3" data-beat="3"></p>
       </div>
       <svg class="layer system" viewBox="0 0 1920 1080" aria-hidden="true"></svg>`,
    );
    const q = (s) => el.querySelector(s);
    q('.title').textContent = copy.title;
    for (const k of ['lead', 'b0', 'b1', 'b2', 'b3']) q(`.s-${k}`).textContent = t[k];

    const NS = 'http://www.w3.org/2000/svg';
    const svg = q('svg.system');
    const make = (name, attrs, parent = svg, text) => {
      const n = document.createElementNS(NS, name);
      for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
      if (text !== undefined) n.textContent = text;
      parent.appendChild(n);
      return n;
    };
    const NODE = { w: 310, h: 160 };
    const P = {
      web: { x: 1040, y: 540 },
      api: { x: 1380, y: 540 },
      queue: { x: 1690, y: 540 },
      w1: { x: 1690, y: 230 },
      w2: { x: 1690, y: 850 },
    };
    // Workers sit above and below the queue, so the edges stay short and nothing crosses.
    const edges = make('g', { class: 'edges' });
    const edge = (a, b) => make('line', { x1: P[a].x, y1: P[a].y, x2: P[b].x, y2: P[b].y }, edges);
    edge('web', 'api');
    edge('api', 'queue');
    const e1 = edge('queue', 'w1');
    const e2 = edge('queue', 'w2');
    const nodes = {};
    for (const [key, label, sub] of [['web', t.web, t.webSub], ['api', t.api, t.apiSub], ['queue', t.queue, t.queueSub],
      ['w1', t.worker, t.workerSub], ['w2', t.worker, t.workerSub]]) {
      const g = make('g', { class: `node n-${key}`, transform: `translate(${P[key].x} ${P[key].y})` });
      const h = key === 'queue' ? 250 : NODE.h;
      make('rect', { x: -NODE.w / 2, y: -h / 2, width: NODE.w, height: h, rx: 28 }, g);
      make('text', { class: 'label', y: key === 'queue' ? -82 : -22, 'text-anchor': 'middle' }, g, label);
      const subText = make('text', { class: 'sub', y: key === 'queue' ? -50 : 12, 'text-anchor': 'middle' }, g);
      // Two lines for the worker's subtitle.
      sub.split(': ').forEach((part, i) => make('tspan', { x: 0, dy: i ? 26 : 0 }, subText, i ? part : sub.includes(': ') ? `${part}:` : part));
      nodes[key] = g;
    }
    // Run-in-progress bars inside the workers, and the worker-gone mark.
    const bars = ['w1', 'w2'].map((k) => {
      const g = nodes[k];
      make('rect', { class: 'track', x: -110, y: 56, width: 220, height: 10, rx: 5 }, g);
      return make('rect', { class: 'run', x: -110, y: 56, width: 0, height: 10, rx: 5 }, g);
    });
    const DOCK = 230; // a claimed job waits left of its worker
    const gone = make('text', { class: 'gone', x: P.w2.x - DOCK, y: P.w2.y + 84, 'text-anchor': 'middle' }, svg, t.gone);
    // The lock deadline of the job held by worker 2: a ring that runs down.
    const ring = make('circle', { class: 'deadline', cx: P.w2.x - DOCK, cy: P.w2.y, r: 50 }, svg);
    const RING = 2 * Math.PI * 50;
    ring.setAttribute('stroke-dasharray', String(RING));
    const job = (cls) => {
      const g = make('g', { class: `job ${cls}` }, svg);
      make('rect', { x: -34, y: -22, width: 68, height: 44, rx: 12 }, g);
      return g;
    };
    const j1 = job('j1');
    const j2 = job('j2');
    const lock = make('text', { class: 'lock' }, svg, t.locked);
    const slot = (i) => ({ x: P.queue.x, y: P.queue.y + 20 + i * 54 });
    const at = (g, p, a = 1) => {
      g.setAttribute('transform', `translate(${p.x} ${p.y})`);
      g.style.opacity = String(a);
    };
    const mix = (a, b, k) => ({ x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k });
    const inW = (k) => ({ x: P[k].x - DOCK, y: P[k].y });

    const S = { j1: null, j2: null, a1: 0, a2: 0, run1: 0, run2: 0, w2: 1, ring: 0, lock: 0, reach: 0 };
    function render() {
      at(j1, S.j1 || P.web, S.a1);
      at(j2, S.j2 || P.web, S.a2);
      bars[0].setAttribute('width', String(220 * S.run1));
      bars[1].setAttribute('width', String(220 * S.run2));
      nodes.w2.style.opacity = String(0.35 + 0.65 * S.w2);
      e2.style.opacity = String(0.35 + 0.65 * S.w2);
      gone.style.opacity = String(1 - S.w2);
      ring.style.opacity = S.ring > 0 && S.ring < 1 ? '1' : '0';
      ring.setAttribute('stroke-dashoffset', String(RING * S.ring));
      lock.style.opacity = String(S.lock);
      lock.setAttribute('x', String(P.w1.x - DOCK));
      lock.setAttribute('y', String(P.w1.y + 66));
      lock.setAttribute('text-anchor', 'middle');
      e1.classList.toggle('is-reaching', S.reach > 0);
      e2.classList.toggle('is-reaching', S.reach > 0);
    }

    function frame(build) {
      Object.assign(S, { j1: null, j2: null, a1: 0, a2: 0, run1: 0, run2: 0, w2: 1, ring: 0, lock: 0, reach: 0 });
      if (build >= 1) Object.assign(S, { j1: slot(0), a1: 1, j2: slot(1), a2: 1 });
      if (build >= 2) Object.assign(S, { j1: inW('w1'), j2: inW('w2'), run1: 0.55, run2: 0.4, lock: 1 });
      if (build >= 3) Object.assign(S, { w2: 0, run2: 0, j2: inW('w1'), run1: 0.2, lock: 1 });
      render();
    }

    function move(key, from, to, ms) {
      return lib.anim.tween({ ms, ease: lib.anim.ease.inOut, onUpdate: (k) => { S[key] = mix(from, to, k); render(); } });
    }

    return {
      show(build, { instant }) {
        Deck.beats(el, build);
        if (instant || build === 0) return frame(build);
        const a = lib.anim;
        if (build === 1) {
          frame(0);
          S.a1 = 1;
          a.timeline([
            () => move('j1', P.web, P.api, 700),
            () => a.wait(250),
            () => move('j1', P.api, slot(0), 700),
            () => { S.a2 = 1; return move('j2', P.web, slot(1), 1100); },
          ]);
        } else if (build === 2) {
          frame(1);
          a.timeline([
            () => a.tween({ ms: 500, onUpdate: (k) => { S.reach = k; render(); } }),
            () => Promise.all([move('j1', slot(0), inW('w1'), 800), move('j2', slot(1), inW('w2'), 800)]).then((r) => r.every(Boolean)),
            () => { S.reach = 0; return a.tween({ ms: 300, onUpdate: (k) => { S.lock = k; render(); } }); },
            () => a.tween({ ms: 1600, ease: a.ease.out, onUpdate: (k) => { S.run1 = 0.55 * k; S.run2 = 0.4 * k; render(); } }),
          ]);
        } else {
          frame(2);
          a.timeline([
            () => a.tween({ ms: 600, onUpdate: (k) => { S.w2 = 1 - k; render(); } }),
            () => a.tween({ ms: 1800, ease: a.ease.linear, onUpdate: (k) => { S.ring = Math.max(0.001, k); render(); } }),
            () => { S.ring = 0; S.run2 = 0; return move('j2', inW('w2'), slot(0), 800); },
            () => move('j2', slot(0), inW('w1'), 800),
            () => a.tween({ ms: 800, onUpdate: (k) => { S.run1 = 0.55 + (0.2 - 0.55) * k; render(); } }),
          ]);
        }
      },
      leave() {},
    };
  },
});
