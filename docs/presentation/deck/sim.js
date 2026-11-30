// SPDX-License-Identifier: GPL-3.0-or-later
// The in-deck simulation (T-091), the fallback when the live app cannot run: key D. Click a cell of
// the Kresna tile, set the wind, run; the members are split over up to four workers running the
// browser copy of the model (lib/model.js, checked against the engine by check_js_model.mjs), and
// the probability fills in as members finish. It is labelled on screen as a copy, not the engine.
(function (root) {
  'use strict';
  const Deck = root.Deck;
  const MEMBERS = 200;
  const DIRS = [0, 45, 90, 135, 180, 225, 270, 315];

  let ui = null;

  function text() {
    return Deck.copy.slides.find((s) => s.id === 'demo').text;
  }

  function build() {
    const t = text();
    const lib = Deck.lib;
    const el = document.createElement('section');
    el.className = 'sim overlay';
    el.setAttribute('role', 'dialog');
    el.setAttribute('aria-label', t.simTitle);
    el.innerHTML = `
      <div class="panel sim-panel">
        <h1 class="title"></h1>
        <p class="body sim-status" aria-live="polite"></p>
        <label class="sim-field"><span class="caption sp-label"></span>
          <input class="sim-speed" type="range" min="0" max="20" step="1" value="6" />
          <output class="lead number sim-speed-out"></output></label>
        <label class="sim-field"><span class="caption to-label"></span>
          <select class="sim-toward"></select></label>
        <button class="sim-run" type="button"></button>
        <div class="sim-progress"><span></span></div>
        <div class="legend"><span class="l-rare"></span><span class="bar"></span><span class="l-always"></span></div>
        <p class="caption sim-caption"></p>
        <button class="sim-close" type="button"></button>
      </div>`;
    document.getElementById('stage').appendChild(el);
    const q = (s) => el.querySelector(s);
    const ens = Deck.copy.slides.find((s) => s.id === 'ensemble').text;
    q('.title').textContent = t.simTitle;
    q('.sp-label').textContent = t.simSpeed;
    q('.to-label').textContent = t.simToward;
    q('.sim-run').textContent = t.simRun;
    q('.sim-caption').textContent = t.simCaption;
    q('.sim-close').textContent = t.simClose;
    q('.l-rare').textContent = ens.rare;
    q('.l-always').textContent = ens.always;
    q('.legend .bar').style.background = lib.raster.legendGradient();
    const names = t.dirs.split(',');
    DIRS.forEach((d, i) => {
      const o = document.createElement('option');
      o.value = String(d);
      o.textContent = `${names[i]} (${d}°)`;
      q('.sim-toward').appendChild(o);
    });
    q('.sim-toward').value = String(Deck.meta.wind.toward_deg);

    const { rows, cols } = Deck.meta;
    const mv = lib.mapview.create(el, { view: { cx: cols / 2, cy: rows / 2, zoom: 1 }, focus: { x: 1360, y: 540 } });
    const prob = lib.raster.layer(rows, cols);
    const counts = new Uint16Array(rows * cols);
    const state = { cell: null, done: 0, total: MEMBERS, running: false, workers: [] };
    mv.layers = [
      () => {
        if (state.done) mv.drawGrid(prob.canvas, { alpha: 0.92, smooth: false });
      },
      () => {},
    ];

    const speedOut = () => (q('.sim-speed-out').textContent = `${q('.sim-speed').value} м/с`);
    q('.sim-speed').addEventListener('input', speedOut);
    speedOut();

    function status(msg) {
      q('.sim-status').textContent = msg;
    }

    function pick(row, col) {
      const fuel = Deck.data['fuel.u8'][row * cols + col];
      if (!Deck.meta.model.fuel[String(fuel)] || Deck.meta.model.fuel[String(fuel)].base_ignition <= 0) {
        status(t.simNotBurnable);
        return false;
      }
      clearResult();
      state.cell = { row, col };
      const m = lib.mapview.marker(state.cell);
      m.alpha = 1;
      mv.layers[1] = m.layer;
      status(t.simHint);
      mv.draw();
      return true;
    }

    // A result belongs to the inputs it was run with: a new point or wind stops the run and clears it.
    function clearResult() {
      stop();
      counts.fill(0);
      state.done = 0;
      q('.sim-progress span').style.transform = 'scaleX(0)';
      status(t.simHint);
      mv.draw();
    }

    // Stops a run, finished or not: workers ended, Run usable again, a pending run() resolved.
    function stop() {
      for (const w of state.workers) w.terminate();
      state.workers = [];
      state.running = false;
      q('.sim-run').disabled = false;
      if (state.url) URL.revokeObjectURL(state.url);
      state.url = null;
      if (state.resolve) {
        const resolve = state.resolve;
        state.resolve = null;
        resolve({ done: state.done, burned: 0, cancelled: true });
      }
    }

    function run({ members = MEMBERS } = {}) {
      if (!state.cell) return Promise.resolve({ done: 0, burned: 0 });
      stop();
      counts.fill(0);
      state.done = 0;
      state.total = members;
      state.running = true;
      const src = document.getElementById('worker:sim.worker').textContent;
      const url = URL.createObjectURL(new Blob([src], { type: 'text/javascript' }));
      state.url = url;
      const n = Math.max(1, Math.min(4, root.navigator.hardwareConcurrency || 2, members));
      const land = { elevation: Deck.data['elevation.f32'], fuel: Deck.data['fuel.u8'], rows, cols, cellSize: Deck.meta.cell_size_m };
      const request = {
        ignition: state.cell,
        wind: { speed: Number(q('.sim-speed').value), towardDeg: Number(q('.sim-toward').value) },
        seed: Deck.meta.demo.seed,
        maxSteps: Deck.meta.demo.max_steps,
      };
      const config = lib.model.configFromMeta(Deck.meta.model);
      const bar = q('.sim-progress span');
      q('.sim-run').disabled = true;
      return new Promise((resolve) => {
        state.resolve = resolve;
        let finished = 0;
        const fail = () => {
          state.resolve = null; // this run reports a failure, not a cancellation
          clearResult();
          status(t.simFailed);
          resolve({ done: 0, burned: 0, failed: true });
        };
        for (let w = 0; w < n; w++) {
          let worker;
          try {
            worker = new Worker(url);
          } catch {
            return fail();
          }
          worker.onerror = fail;
          worker.onmessageerror = fail;
          const mine = [];
          for (let k = w; k < members; k += n) mine.push(k);
          worker.onmessage = (e) => {
            if (e.data.type === 'member') {
              const b = e.data.burned;
              for (let i = 0; i < b.length; i++) counts[i] += b[i];
              state.done++;
              lib.raster.drawProbability(prob, counts, state.done, 1);
              bar.style.transform = `scaleX(${state.done / members})`;
              status(`${t.simRunning}: ${state.done} ${t.simOf} ${members} ${t.simDone}`);
              mv.draw();
            } else if (++finished === n) {
              state.resolve = null;
              stop();
              status(`${members} ${t.simDone}`);
              let burned = 0;
              for (const c of counts) if (c) burned++;
              resolve({ done: state.done, burned });
            }
          };
          worker.postMessage({ land, config, request, members: mine });
          state.workers.push(worker);
        }
      });
    }

    mv.map.addEventListener('click', (e) => {
      const r = mv.map.getBoundingClientRect();
      const k = r.width / 1920;
      const x = (e.clientX - r.left) / k;
      const y = (e.clientY - r.top) / k;
      const s = mv.scale();
      const col = Math.floor(mv.view.cx + (x - mv.focus.x) / s);
      const row = Math.floor(mv.view.cy + (y - mv.focus.y) / s);
      if (row >= 0 && row < rows && col >= 0 && col < cols) pick(row, col);
    });
    q('.sim-speed').addEventListener('input', clearResult); // while dragging, not only on release
    q('.sim-toward').addEventListener('change', clearResult);
    q('.sim-run').addEventListener('click', () => run());
    q('.sim-close').addEventListener('click', () => Deck.closeOverlays());

    return { el, mv, pick, run, stop, status, state: () => ({ running: state.running, done: state.done }) };
  }

  Deck.sim = {
    open() {
      if (!ui) ui = build();
      ui.el.classList.add('is-open');
      ui.status(text().simHint);
      if (!ui.picked) {
        ui.pick(Deck.meta.ignition.row, Deck.meta.ignition.col);
        ui.picked = true;
      }
      ui.mv.draw();
      ui.el.querySelector('.sim-run').focus();
    },
    close() {
      if (!ui) return;
      ui.stop();
      ui.el.classList.remove('is-open');
    },
    pick(row, col) {
      if (!ui) this.open();
      return ui.pick(row, col);
    },
    run(opts) {
      if (!ui) this.open();
      return ui.run(opts);
    },
    state() {
      return ui ? ui.state() : { running: false, done: 0 };
    },
  };

  const setTheme = Deck.setTheme;
  Deck.setTheme = function (theme) {
    setTheme(theme);
    if (ui && ui.el.classList.contains('is-open')) ui.mv.draw();
  };

  Deck.closeOverlays = function () {
    Deck.sim.close();
    if (Deck.speaker && Deck.speaker.closeOverlay) Deck.speaker.closeOverlay();
  };
})(globalThis);
