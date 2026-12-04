// SPDX-License-Identifier: GPL-3.0-or-later
// Offline walk of the motion deck (T-091): opens dist-docs/deck.html from disk with every network
// request blocked, runs the named cases below, walks every build in light and dark at each size,
// saves screenshots to dist-docs/deck-shots/<size>/<theme>/<slide>.<build>.png, and exits 1 on any
// failure (a console error, a page error, a blocked request, a stage outside the window, clipped text).
//
//   node scripts/docs/check_deck.mjs [--slide <id>] [--sizes 1920x1080,1280x720] [--reduced] [--perf]
//                                    [--no-shots] [--headed]
//
// Needs the web/ dependencies and Playwright's Chromium (npm ci in web/).
import { createRequire } from 'node:module';
import { existsSync, mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const require = createRequire(resolve(root, 'web/package.json'));
const { chromium } = require('playwright');

const args = process.argv.slice(2);
const flag = (name) => args.includes(name);
const option = (name, fallback) => {
  const i = args.indexOf(name);
  return i >= 0 ? args[i + 1] : fallback;
};
const DECK = resolve(root, option('--deck', 'dist-docs/deck.html'));
const SIZES = option('--sizes', '1920x1080,1280x720,1280x800,1024x768')
  .split(',')
  .map((s) => s.split('x').map(Number));
const ONLY = option('--slide', null);
const SHOTS = !flag('--no-shots');
const url = pathToFileURL(DECK).href;

const results = [];
const record = (name, ok, detail = '') => {
  results.push({ name, ok, detail });
  console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${detail ? `: ${detail}` : ''}`);
};

async function openDeck(browser, { width = 1920, height = 1080, reduced = false, init = null, hash = '' } = {}) {
  const context = await browser.newContext({
    viewport: { width, height },
    reducedMotion: reduced ? 'reduce' : 'no-preference',
  });
  const problems = [];
  await context.route('**/*', (route) => {
    const u = route.request().url();
    if (/^(file|data|blob):/.test(u)) return route.continue();
    problems.push(`request blocked: ${u}`);
    return route.abort();
  });
  if (init) await context.addInitScript(init);
  const page = await context.newPage();
  page.on('console', (m) => m.type() === 'error' && problems.push(`console: ${m.text()}`));
  page.on('pageerror', (e) => problems.push(`page error: ${e.message}`));
  await page.goto(url + hash);
  await page.waitForFunction(() => window.Deck && window.Deck.isReady === true, null, { timeout: 30000 });
  return { context, page, problems };
}

const state = (page) => page.evaluate(() => window.Deck.state());
// Settled: no animation loop of the deck and no CSS transition or animation still running. An
// ambient loop (infinite iterations: the live dot, the system slide's wires) never ends, so it is not waited for.
const settle = (page) =>
  page
    .waitForFunction(
      () =>
        window.Deck.state().loops === 0 &&
        document
          .getAnimations()
          .every((a) => a.playState !== 'running' || a.effect?.getTiming().iterations === Infinity),
      null,
      { timeout: 30000 },
    )
    .catch(() => {});

async function layoutProblems(page) {
  return page.evaluate(() => {
    const out = [];
    const stage = document.getElementById('stage').getBoundingClientRect();
    if (stage.left < -1 || stage.top < -1 || stage.right > innerWidth + 1 || stage.bottom > innerHeight + 1) {
      out.push(`stage outside the window: ${JSON.stringify(stage)}`);
    }
    for (const el of document.querySelectorAll('.slide.is-current :is(h1, h2, h3, p, li, dt, dd, .fit)')) {
      if (el.clientWidth > 0 && el.scrollWidth > el.clientWidth + 1) {
        out.push(`clipped text: "${el.textContent.trim().slice(0, 40)}"`);
      }
      // Text that escapes its panel or card is clipped for the audience even if its own box grew.
      const box = el.closest('.panel, .card, .map-note');
      if (box && el.getClientRects().length) {
        const r = document.createRange();
        r.selectNodeContents(el);
        const t = r.getBoundingClientRect();
        const b = box.getBoundingClientRect();
        if (t.right > b.right + 1 || t.bottom > b.bottom + 1) {
          out.push(`text outside its panel: "${el.textContent.trim().slice(0, 40)}"`);
        }
      }
    }
    // SVG labels must stay inside the box they label.
    for (const g of document.querySelectorAll('.slide.is-current svg g.node')) {
      const box = g.querySelector('rect').getBoundingClientRect();
      for (const t of g.querySelectorAll('text')) {
        const r = t.getBoundingClientRect();
        if (r.width && (r.left < box.left - 1 || r.right > box.right + 1)) {
          out.push(`label outside its box: "${t.textContent.trim().slice(0, 40)}"`);
        }
      }
    }
    return out;
  });
}

async function caseNavigation(browser) {
  const { context, page, problems } = await openDeck(browser);
  const builds = await page.evaluate(() => window.Deck.slides[0].builds);
  for (let i = 0; i < builds; i++) await page.keyboard.press('Space');
  const s = await state(page);
  record('navigation', s.slide === 1 && s.build === 0 && !problems.length, JSON.stringify({ s, problems }));
  await context.close();
}

async function caseRapid(browser) {
  const { context, page, problems } = await openDeck(browser);
  for (let i = 0; i < 5; i++) await page.keyboard.press('ArrowRight', { delay: 5 });
  for (let i = 0; i < 5; i++) await page.keyboard.press('ArrowLeft', { delay: 5 });
  const s = await state(page);
  record('rapid navigation', s.slide === 0 && s.build === 0 && s.loops <= 1 && !problems.length,
    JSON.stringify({ s, problems }));
  await context.close();
}

async function caseTheme(browser) {
  const { context, page, problems } = await openDeck(browser);
  const before = await state(page);
  await page.keyboard.press('t');
  const after = await state(page);
  const attr = await page.evaluate(() => document.documentElement.dataset.theme);
  await page.reload();
  await page.waitForFunction(() => window.Deck && window.Deck.isReady === true);
  const reloaded = await state(page);
  const ok = before.theme !== after.theme && attr === after.theme && reloaded.theme === after.theme && !problems.length;
  record('theme key', ok, JSON.stringify({ before: before.theme, after: after.theme, attr, reloaded: reloaded.theme, problems }));
  await context.close();
}

async function caseReduced(browser) {
  const { context, page, problems } = await openDeck(browser, { reduced: true });
  const total = await page.evaluate(() => window.Deck.slides.reduce((n, s) => n + s.builds, 0));
  let maxLoops = 0;
  for (let i = 0; i < total; i++) {
    await page.keyboard.press('ArrowRight');
    maxLoops = Math.max(maxLoops, (await state(page)).loops);
  }
  record('reduced motion', maxLoops === 0 && !problems.length, JSON.stringify({ maxLoops, problems }));
  await context.close();
}

async function caseRestricted(browser) {
  const init = () => {
    Object.defineProperty(window, 'localStorage', { get() { throw new Error('storage denied'); } });
    window.open = () => { throw new Error('popup denied'); };
    Element.prototype.requestFullscreen = () => Promise.reject(new Error('fullscreen denied'));
  };
  const { context, page, problems } = await openDeck(browser, { init });
  for (const key of ['f', 't', 's', 'ArrowRight']) await page.keyboard.press(key);
  await page.waitForTimeout(300);
  record('restricted environment', !problems.length, problems.join('; '));
  await context.close();
}

async function caseWebgl(browser) {
  const init = () => {
    window.__webgl = 0;
    const get = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (kind, ...rest) {
      if (/^webgl/.test(kind)) window.__webgl++;
      return get.call(this, kind, ...rest);
    };
  };
  const { context, page, problems } = await openDeck(browser, { init });
  const n = await page.evaluate(() => window.Deck.slides.length);
  for (let round = 0; round < 2; round++) {
    for (let s = 0; s < n; s++) await page.evaluate((i) => window.Deck.go(i, 0, { instant: true }), s);
  }
  const count = await page.evaluate(() => window.__webgl);
  record('one webgl context', count <= 1 && !problems.length, JSON.stringify({ count, problems }));
  await context.close();
}

async function caseThemeRedraw(browser) {
  const { context, page, problems } = await openDeck(browser);
  const index = await page.evaluate(() => window.Deck.slides.findIndex((s) => s.el.querySelector('.map')));
  if (index < 0) {
    record('theme change redraws', true, 'skipped: no slide draws a map yet');
    return context.close();
  }
  // What the audience sees: a patch of the map in the stage's lower right corner.
  const pixel = async () => (await page.screenshot({ clip: { x: 1700, y: 900, width: 40, height: 40 } })).toString('base64');
  await page.evaluate((i) => window.Deck.go(i, 0, { instant: true }), index);
  await page.evaluate(() => window.Deck.setTheme('light'));
  await settle(page);
  const light = await pixel();
  await page.keyboard.press('t');
  await settle(page);
  const dark = await pixel();
  record('theme change redraws', light !== dark && !problems.length, problems.join('; '));
  await context.close();
}

async function caseSimulation(browser) {
  const { context, page, problems } = await openDeck(browser);
  await page.keyboard.press('d');
  const open = await page.evaluate(() => !!document.querySelector('.sim.is-open'));
  await page.evaluate(() => window.Deck.sim.pick(247, 262));
  const result = await page.evaluate(() => window.Deck.sim.run({ members: 8 }));
  await page.keyboard.press('Escape');
  const closed = await page.evaluate(() => !document.querySelector('.sim.is-open'));
  const ok = open && closed && result.done === 8 && result.burned > 100 && !problems.length;
  record('simulation', ok, JSON.stringify({ open, closed, result, problems }));
  await context.close();
}

async function caseSpeaker(browser) {
  const { context, page, problems } = await openDeck(browser);
  const speakerState = (pop) => pop.evaluate(() => {
    const el = document.querySelector('[data-speaker]');
    return el ? { slide: Number(el.dataset.slide), build: Number(el.dataset.build) } : null;
  });
  let [pop] = await Promise.all([page.waitForEvent('popup'), page.keyboard.press('s')]);
  await pop.waitForSelector('[data-speaker]');
  await page.keyboard.press('ArrowRight');
  const d = await state(page);
  const follows = JSON.stringify(await speakerState(pop)) === JSON.stringify({ slide: d.slide, build: d.build });
  record('speaker follows', follows && !problems.length, JSON.stringify({ deck: d, speaker: await speakerState(pop), problems }));
  await pop.keyboard.press('ArrowRight');
  await pop.keyboard.press('ArrowRight');
  const after = await state(page);
  const drives = after.slide * 10 + after.build > d.slide * 10 + d.build;
  record('speaker drives', drives && !problems.length, JSON.stringify({ before: d, after, problems }));
  await pop.close();
  await page.waitForFunction(() => !window.open || true);
  await page.waitForTimeout(300);
  [pop] = await Promise.all([page.waitForEvent('popup'), page.keyboard.press('s')]);
  await pop.waitForSelector('[data-speaker]');
  await page.keyboard.press('ArrowRight');
  const again = await state(page);
  const reopens = JSON.stringify(await speakerState(pop)) === JSON.stringify({ slide: again.slide, build: again.build });
  record('speaker reopens', reopens && !problems.length, JSON.stringify({ deck: again, speaker: await speakerState(pop), problems }));
  await context.close();
}

async function caseSimulationEdges(browser) {
  const { context, page, problems } = await openDeck(browser);
  await page.keyboard.press('d');
  await page.evaluate(() => { window.__run = window.Deck.sim.run({ members: 200 }); });
  await page.waitForTimeout(300);
  await page.keyboard.press('Escape');
  await page.keyboard.press('d');
  const runEnabled = await page.evaluate(() => !document.querySelector('.sim-run').disabled);
  await page.focus('.sim-speed');
  await page.keyboard.press('Escape');
  const closedFromSlider = await page.evaluate(() => !document.querySelector('.sim.is-open'));
  record('simulation closes mid-run and from a control', runEnabled && closedFromSlider && !problems.length,
    JSON.stringify({ runEnabled, closedFromSlider, problems }));
  await context.close();
}

async function caseContextLoss(browser) {
  const { context, page, problems } = await openDeck(browser);
  const lit = await page.evaluate(() => {
    const T = window.Deck.lib.terrain;
    const gl = T.get().canvas.getContext('webgl2');
    gl.getExtension('WEBGL_lose_context').loseContext();
    const c = T.bitmap({ azimuthDeg: 200 });
    const d = c.getContext('2d').getImageData(c.width / 2, c.height / 2, 1, 1).data;
    return d[3] > 0 && d[0] + d[1] + d[2] > 0;
  });
  record('relief survives a lost GPU context', lit && !problems.filter((p) => !/CONTEXT_LOST|context lost/i.test(p)).length,
    JSON.stringify({ lit, problems }));
  await context.close();
}

async function caseMinors(browser) {
  // A hand-typed hash before the first slide.
  {
    const { context, page, problems } = await openDeck(browser, { hash: '#/0.3' });
    const s = await state(page);
    record('hash before the first slide', s.slide === 0 && !problems.length, JSON.stringify({ s, problems }));
    await context.close();
  }
  // The model slide takes its parameters from the bake (meta.model), not from code.
  {
    const { context, page, problems } = await openDeck(browser);
    const label = await page.evaluate(() => {
      const D = window.Deck;
      D.meta.model.fuel_moisture_fraction = 0.6;
      const i = D.slides.findIndex((s) => s.id === 'model');
      D.go(i, 0, { instant: true });
      return Array.from(D.slides[i].el.querySelectorAll('svg text')).map((t) => t.textContent);
    });
    record('model slide reads meta.model', label.includes('0,270') && !problems.length, JSON.stringify({ label, problems }));
    await context.close();
  }
  // The simulation overlay follows a theme change made while it is open.
  {
    const { context, page, problems } = await openDeck(browser);
    await page.evaluate(() => window.Deck.setTheme('light'));
    await page.keyboard.press('d');
    await page.waitForTimeout(300);
    const patch = async () => (await page.screenshot({ clip: { x: 1700, y: 300, width: 40, height: 40 } })).toString('base64');
    const before = await patch();
    await page.evaluate(() => window.Deck.setTheme('dark'));
    await page.waitForTimeout(300);
    const after = await patch();
    record('simulation follows the theme', before !== after && !problems.length, problems.join('; '));
    await context.close();
  }
  // The speaker clock stops when its window closes, and the speaker reconnects after a reload.
  {
    const { context, page, problems } = await openDeck(browser);
    let [pop] = await Promise.all([page.waitForEvent('popup'), page.keyboard.press('s')]);
    await pop.waitForSelector('[data-speaker]');
    await page.reload();
    await page.waitForFunction(() => window.Deck && window.Deck.isReady === true);
    // From a file the reloaded deck has a new origin, so S replaces the old window with a new one.
    [pop] = await Promise.all([page.waitForEvent('popup'), page.keyboard.press('s')]);
    await pop.waitForSelector('[data-speaker]');
    await page.keyboard.press('ArrowRight');
    const d = await state(page);
    const sp = await pop.evaluate(() => {
      const el = document.querySelector('[data-speaker]');
      return { slide: Number(el.dataset.slide), build: Number(el.dataset.build) };
    });
    record('speaker reconnects after a reload', sp.slide === d.slide && sp.build === d.build && !problems.length,
      JSON.stringify({ deck: d, speaker: sp, problems }));
    await pop.close();
    await page.waitForTimeout(1200);
    const ticking = await page.evaluate(() => window.Deck.speaker.ticking());
    record('speaker clock stops with its window', ticking === false, JSON.stringify({ ticking }));
    await context.close();
  }
}

async function caseCodex(browser) {
  // A new ignition point while a run is going stops the run and clears its result.
  {
    const { context, page, problems } = await openDeck(browser);
    await page.keyboard.press('d');
    await page.evaluate(() => { window.Deck.sim.run({ members: 200 }); });
    await page.waitForTimeout(600);
    await page.evaluate(() => window.Deck.sim.pick(200, 200));
    await page.waitForTimeout(600);
    const st = await page.evaluate(() => window.Deck.sim.state());
    record('new inputs clear a running result', !st.running && st.done === 0 && !problems.length, JSON.stringify({ st, problems }));
    await context.close();
  }
  // A worker that cannot start leaves the simulation usable, with a message.
  {
    const init = () => { window.Worker = function () { throw new Error('worker blocked'); }; };
    const { context, page, problems } = await openDeck(browser, { init });
    await page.keyboard.press('d');
    const r = await page.evaluate(() => window.Deck.sim.run({ members: 8 }));
    const enabled = await page.evaluate(() => !document.querySelector('.sim-run').disabled);
    record('a blocked worker fails cleanly', r.failed === true && enabled && !problems.length, JSON.stringify({ r, enabled, problems }));
    await context.close();
  }
  // Keys in the speaker window do not move the deck behind an open simulation; Esc there closes it.
  {
    const { context, page, problems } = await openDeck(browser);
    const [pop] = await Promise.all([page.waitForEvent('popup'), page.keyboard.press('s')]);
    await pop.waitForSelector('[data-speaker]');
    await page.keyboard.press('d');
    const before = await state(page);
    await pop.keyboard.press('PageDown');
    const after = await state(page);
    await pop.keyboard.press('Escape');
    const closed = await page.evaluate(() => !document.querySelector('.sim.is-open'));
    record('speaker keys respect the simulation', before.slide === after.slide && before.build === after.build && closed && !problems.length,
      JSON.stringify({ before, after, closed, problems }));
    await context.close();
  }
}

async function caseCodex2(browser) {
  // Dragging the wind slider clears a running result at once, and the status stops saying "calculating".
  {
    const { context, page, problems } = await openDeck(browser);
    await page.keyboard.press('d');
    await page.evaluate(() => { window.Deck.sim.run({ members: 200 }); });
    await page.waitForTimeout(600);
    await page.evaluate(() => {
      const s = document.querySelector('.sim-speed');
      s.value = '12';
      s.dispatchEvent(new Event('input', { bubbles: true }));
    });
    const st = await page.evaluate(() => ({ ...window.Deck.sim.state(), status: document.querySelector('.sim-status').textContent }));
    const running = window => window;
    const calculating = await page.evaluate(() => {
      const t = window.Deck.copy.slides.find((s) => s.id === 'demo').text.simRunning;
      return document.querySelector('.sim-status').textContent.includes(t);
    });
    record('dragging the wind clears the result', !st.running && st.done === 0 && !calculating && !problems.length,
      JSON.stringify({ st, calculating, problems }));
    await context.close();
  }
  // A worker that fails after some members leaves an empty progress bar and a usable Run.
  {
    const init = () => {
      window.Worker = class {
        constructor() {
          setTimeout(() => {
            this.onmessage({ data: { type: 'member', member: 0, burned: new Uint8Array(512 * 512) } });
            this.onerror(new Event('error'));
          }, 50);
        }
        postMessage() {}
        terminate() {}
      };
    };
    const { context, page, problems } = await openDeck(browser, { init });
    await page.keyboard.press('d');
    const r = await page.evaluate(() => window.Deck.sim.run({ members: 8 }));
    const ui = await page.evaluate(() => ({
      enabled: !document.querySelector('.sim-run').disabled,
      bar: document.querySelector('.sim-progress span').style.transform,
    }));
    record('a worker failing mid-run resets the progress', r.failed === true && ui.enabled && ui.bar === 'scaleX(0)' && !problems.length,
      JSON.stringify({ r, ui, problems }));
    await context.close();
  }
}

async function walk(browser, [width, height], theme, reduced) {
  const name = `walk ${width}x${height} ${theme}${reduced ? ' reduced' : ''}`;
  const { context, page, problems } = await openDeck(browser, { width, height, reduced });
  await page.evaluate((t) => window.Deck.setTheme(t), theme);
  await page.waitForTimeout(400); // the deck warms the relief of the theme while idle, as on stage
  const slides = await page.evaluate(() => window.Deck.slides.map((s) => ({ id: s.id, builds: s.builds })));
  const dir = resolve(root, `dist-docs/deck-shots/${width}x${height}/${theme}`);
  if (SHOTS) mkdirSync(dir, { recursive: true });
  const issues = [];
  const fps = [];
  for (const [index, slide] of slides.entries()) {
    if (ONLY && slide.id !== ONLY) continue;
    if (flag('--perf')) {
      // Warm-up: a talk reaches each slide in a warm browser; the first frames of a fresh one are not the talk.
      for (let build = 0; build < slide.builds; build++) {
        await page.evaluate(([s, b]) => window.Deck.go(s, b, { instant: true }), [index, build]);
        await page.waitForTimeout(100);
      }
      await page.evaluate((s) => window.Deck.go(Math.max(0, s - 1), 0, { instant: true }), index);
      await page.waitForTimeout(200);
    }
    for (let build = 0; build < slide.builds; build++) {
      if (flag('--perf')) await page.evaluate(() => window.Deck.perf.start());
      await page.evaluate(([s, b]) => window.Deck.go(s, b, { instant: false, from: b - 1 }), [index, build]);
      await settle(page);
      if (flag('--perf')) {
        const p = await page.evaluate(() => window.Deck.perf.stop());
        if (p.ms > 300) fps.push({ at: `${slide.id}.${build}`, fps: Math.round(p.fps) });
      }
      for (const issue of await layoutProblems(page)) issues.push(`${slide.id}.${build}: ${issue}`);
      if (SHOTS) await page.screenshot({ path: resolve(dir, `${String(index).padStart(2, '0')}-${slide.id}.${build}.png`) });
    }
  }
  const slow = fps.filter((f) => f.fps < 50);
  record(name, !issues.length && !problems.length && !slow.length,
    [...issues, ...problems, ...slow.map((f) => `${f.at} at ${f.fps} fps`)].join('; '));
  await context.close();
}

if (!existsSync(DECK)) {
  console.error(`missing ${DECK}: run scripts/docs/build_deck.py first`);
  process.exit(1);
}
// The named cases test behaviour and run headless; the walks run in a visible browser with --perf,
// where frame timing is real (a headless browser has no display to pace frames).
const headless = await chromium.launch({ args: ['--enable-gpu'] });
const browser = flag('--perf') || flag('--headed') ? await chromium.launch({ headless: false, args: ['--enable-gpu'] }) : headless;
try {
  const guarded = async (name, fn) => {
    try {
      await fn(headless);
    } catch (e) {
      record(name, false, `crashed: ${e.message.split('\n')[0]}`);
    }
  };
  if (!ONLY) {
    await guarded('simulation edges', caseSimulationEdges);
    await guarded('context loss', caseContextLoss);
    await guarded('minors', caseMinors);
    await guarded('codex', caseCodex);
    await guarded('codex 2', caseCodex2);
    await caseNavigation(headless);
    await caseRapid(headless);
    await caseTheme(headless);
    await caseReduced(headless);
    await caseRestricted(headless);
    await caseWebgl(headless);
    await caseThemeRedraw(headless);
    await caseSimulation(headless);
    await guarded('speaker', caseSpeaker);
  }
  for (const size of SIZES) {
    for (const theme of ['light', 'dark']) await walk(browser, size, theme, flag('--reduced'));
  }
} finally {
  await headless.close();
  if (browser !== headless) await browser.close();
}
const failed = results.filter((r) => !r.ok);
console.log(`${results.length - failed.length}/${results.length} passed`);
process.exit(failed.length ? 1 : 0);
