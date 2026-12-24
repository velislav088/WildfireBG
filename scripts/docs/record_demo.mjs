// SPDX-License-Identifier: GPL-3.0-or-later
// Records the scripted demo videos (T-085) against a running local stack.
//
//   node scripts/docs/record_demo.mjs --version 3            record and encode the 3-minute video
//   node scripts/docs/record_demo.mjs --version 5 --version 10
//   node scripts/docs/record_demo.mjs --shotlist             write docs/presentation/demo-videos.md
//
// The app must be running from this checkout (scripts/dev/demo.ps1 start) with the Kresna and synthetic landscapes.
// The storyboard is docs/presentation/demo-storyboard.json. Output goes to dist-docs/demo-videos/
// (git-ignored): demo-<n>min.mp4 with the Bulgarian captions burned in, and demo-<n>min.srt.
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..', '..');
const require = createRequire(path.join(root, 'web', 'package.json'));
const storyboard = JSON.parse(fs.readFileSync(path.join(root, 'docs/presentation/demo-storyboard.json'), 'utf8'));
const bg = JSON.parse(fs.readFileSync(path.join(root, 'web/src/i18n/locales/bg/common.json'), 'utf8'));
const home = JSON.parse(fs.readFileSync(path.join(root, 'web/src/i18n/locales/bg/home.json'), 'utf8'));

const args = process.argv.slice(2);
const flag = (name) => args.includes(name);
const values = (name) => args.flatMap((a, i) => (a === name ? [args[i + 1]] : []));
const base = values('--base')[0] ?? 'http://127.0.0.1:5173';
const outDir = path.resolve(root, values('--out')[0] ?? 'dist-docs/demo-videos');
const ffmpeg = process.env.FFMPEG ?? 'ffmpeg';

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')}`;

function shotsFor(version) {
  return storyboard.shots.filter((s) => s.seconds[String(version)] !== undefined);
}

function writeShotlist() {
  const lines = [
    '# Demo videos: shot list (T-085)',
    '',
    'Generated from [`demo-storyboard.json`](demo-storyboard.json) by `node scripts/docs/record_demo.mjs --shotlist`.',
    'Do not edit by hand: change the storyboard and regenerate. Three versions are recorded from the same',
    'script against the running local stack at 1920 × 1080, with Bulgarian captions burned into the picture',
    'and written to an `.srt`. There is no voice. The times are the planned time on screen per shot.',
    '',
    `The captions and the recorded videos show model ${storyboard.model_version}. The live model is the one in`,
    '`config/spread_model.yaml`. The recorder stops while the two differ: record from a checkout that still runs',
    'the older model, or first rewrite the captions and their `model_version` and update the recorder\'s actions:',
    '`time` and `length` still look for labels and controls that the current app has moved or replaced.',
    ...(storyboard.measured ? ['', storyboard.measured] : []),
    '',
    '| Shot | Kind | 3 min | 5 min | 10 min | Caption |',
    '|------|------|------:|------:|-------:|---------|',
  ];
  const total = { 3: 0, 5: 0, 10: 0 };
  for (const s of storyboard.shots) {
    const cell = (v) => {
      const sec = s.seconds[String(v)];
      if (sec === undefined) return '';
      total[v] += sec;
      return mmss(sec);
    };
    lines.push(`| \`${s.id}\` | ${s.kind} | ${cell(3)} | ${cell(5)} | ${cell(10)} | ${s.caption} |`);
  }
  lines.push(`| **Total** | | **${mmss(total[3])}** | **${mmss(total[5])}** | **${mmss(total[10])}** | |`);
  lines.push('', 'The run shots also wait for the real engine, so the recorded length can be a few seconds longer.', '');
  const file = path.join(root, 'docs/presentation/demo-videos.md');
  fs.writeFileSync(file, lines.join('\n'));
  console.log(`wrote ${path.relative(root, file)} (planned ${mmss(total[3])}, ${mmss(total[5])}, ${mmss(total[10])})`);
}

function cardHtml(card) {
  const esc = (t) => t.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  return `<!doctype html><meta charset="utf-8"><style>
    html,body{margin:0;height:100%;background:#f6f8f7;color:#1a2321;font-family:"Segoe UI Variable","Segoe UI",system-ui,sans-serif}
    main{height:100%;display:flex;flex-direction:column;justify-content:center;padding:0 220px 80px;box-sizing:border-box;animation:in .7s ease-out}
    h1{font-size:92px;line-height:1.08;margin:0 0 40px;letter-spacing:-.01em}
    p{font-size:42px;line-height:1.35;margin:0 0 16px;color:#33413d}
    .note{margin-top:36px;font-size:38px;font-weight:600;color:#1d7a5f}
    @keyframes in{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
  </style><main><h1>${esc(card.title)}</h1>${card.lines.map((l) => `<p>${esc(l)}</p>`).join('')}${
    card.note ? `<p class="note">${esc(card.note)}</p>` : ''
  }</main>`;
}

const cursorScript = () => {
  const style = document.createElement('style');
  style.textContent = `
    #__cursor{position:fixed;z-index:2147483647;width:26px;height:26px;margin:-5px 0 0 -5px;pointer-events:none;
      background:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'><path d='M3 2l7.5 19 2.7-7.8L21 10.5z' fill='white' stroke='black' stroke-width='1.6' stroke-linejoin='round'/></svg>") no-repeat;
      filter:drop-shadow(0 1px 2px rgba(0,0,0,.45));display:none}
    .__ripple{position:fixed;z-index:2147483646;width:14px;height:14px;margin:-7px 0 0 -7px;border-radius:50%;pointer-events:none;
      border:3px solid rgba(29,122,95,.9);animation:__r .6s ease-out forwards}
    @keyframes __r{to{transform:scale(4);opacity:0}}`;
  const install = () => {
    document.head.appendChild(style);
    const c = document.createElement('div');
    c.id = '__cursor';
    document.body.appendChild(c);
    addEventListener('mousemove', (e) => {
      c.style.display = 'block';
      c.style.left = `${e.clientX}px`;
      c.style.top = `${e.clientY}px`;
    }, true);
    addEventListener('mousedown', (e) => {
      const r = document.createElement('div');
      r.className = '__ripple';
      r.style.left = `${e.clientX}px`;
      r.style.top = `${e.clientY}px`;
      document.body.appendChild(r);
      setTimeout(() => r.remove(), 700);
    }, true);
  };
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', install);
  else install();
};

function srtTime(s) {
  const ms = Math.max(0, Math.round(s * 1000));
  const h = Math.floor(ms / 3600000);
  const m = Math.floor((ms % 3600000) / 60000);
  const sec = Math.floor((ms % 60000) / 1000);
  const r = ms % 1000;
  const p = (n, w = 2) => String(n).padStart(w, '0');
  return `${p(h)}:${p(m)}:${p(sec)},${p(r, 3)}`;
}

function wrap(text, width = 60) {
  const words = text.split(' ');
  const lines = [];
  let line = '';
  for (const w of words) {
    if ((line + ' ' + w).trim().length > width && line) {
      lines.push(line);
      line = w;
    } else line = (line + ' ' + w).trim();
  }
  if (line) lines.push(line);
  return lines.join('\n');
}

function writeSrt(file, cues) {
  const body = cues
    .map((c, i) => `${i + 1}\n${srtTime(c.start + 0.3)} --> ${srtTime(c.end - 0.2)}\n${wrap(c.text)}\n`)
    .join('\n');
  fs.writeFileSync(file, body, 'utf8');
}

function encode(name) {
  // fontsdir has no drive letter on purpose: a colon inside the filter string would need escaping.
  const filter = `ass=${name}.ass:fontsdir=/Windows/Fonts`;
  const mp4 = `${name}.mp4`;
  const r = spawnSync(
    ffmpeg,
    ['-y', '-loglevel', 'error', '-i', `${name}.webm`, '-vf', filter, '-r', '30', '-c:v', 'libx264', '-crf', '20', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an', mp4],
    { cwd: outDir, stdio: 'inherit' },
  );
  if (r.status !== 0) throw new Error(`ffmpeg failed (${r.status})`);
}

function assTime(s) {
  const cs = Math.max(0, Math.round(s * 100));
  const h = Math.floor(cs / 360000);
  const m = Math.floor((cs % 360000) / 6000);
  const sec = Math.floor((cs % 6000) / 100);
  const c = cs % 100;
  const p = (n) => String(n).padStart(2, '0');
  return `${h}:${p(m)}:${p(sec)}.${p(c)}`;
}

// The burned-in captions come from an .ass file written here, so the size, margins and box are
// stated in pixels of the 1920 x 1080 picture (an .srt would be scaled from a 384 x 288 canvas).
function writeAss(file, cues) {
  const head = [
    '[Script Info]',
    'ScriptType: v4.00+',
    'PlayResX: 1920',
    'PlayResY: 1080',
    'WrapStyle: 0',
    'ScaledBorderAndShadow: yes',
    '',
    '[V4+ Styles]',
    'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
    'Style: Default,Segoe UI Semibold,30,&H00FFFFFF,&H000000FF,&H40141414,&H00000000,0,0,0,0,100,100,0,0,3,12,0,2,430,70,128,1',
    '',
    '[Events]',
    'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text',
  ];
  const lines = cues.map(
    (c) => `Dialogue: 0,${assTime(c.start + 0.3)},${assTime(c.end - 0.2)},Default,,0,0,0,,${wrap(c.text).replace(/\n/g, '\\N')}`,
  );
  fs.writeFileSync(file, [...head, ...lines, ''].join('\n'), 'utf8');
}

async function record(version) {
  const { chromium } = require('@playwright/test');
  fs.mkdirSync(outDir, { recursive: true });
  const tmp = path.join(outDir, `.raw-${version}`);
  fs.rmSync(tmp, { recursive: true, force: true });
  const browser = await chromium.launch();
  const context = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
    locale: 'bg-BG',
    recordVideo: { dir: tmp, size: { width: 1920, height: 1080 } },
  });
  await context.addInitScript(cursorScript);
  const page = await context.newPage();
  // What the recorded runs say about their model. --base can point at another app than this checkout's.
  const runUrls = new Set();
  page.on('response', (response) => {
    const { origin, pathname } = new URL(response.url());
    if (/^\/v1\/runs\/run_[0-9a-f]+$/.test(pathname)) runUrls.add(origin + pathname);
  });
  const t0 = Date.now();
  const now = () => (Date.now() - t0) / 1000;
  const cues = [];
  let mouse = { x: 960, y: 540 };

  const glide = async (x, y, steps = 28) => {
    await page.mouse.move(x, y, { steps });
    mouse = { x, y };
  };
  const clickAt = async (x, y) => {
    await glide(x, y);
    await sleep(300);
    await page.mouse.click(x, y);
  };
  const clickEl = async (locator) => {
    await locator.scrollIntoViewIfNeeded();
    const b = await locator.boundingBox();
    await clickAt(b.x + b.width / 2, b.y + b.height / 2);
  };
  const overEl = async (locator) => {
    const b = await locator.boundingBox();
    await glide(b.x + b.width / 2, b.y + b.height / 2);
  };
  const extent = () => page.locator('.landscape-extent').boundingBox();
  // The page shows the id without "run_"; the title has all of it. No run yet: an empty string.
  const runId = () => page.evaluate(() => document.querySelector('.run-id[title]')?.title ?? '');
  const runAndWait = async () => {
    const before = await runId();
    await clickEl(page.getByRole('button', { name: bg.controls.run }));
    await page.waitForFunction(
      ([prev, done]) => {
        const id = document.querySelector('.run-id[title]')?.title;
        return id && id !== prev && document.querySelector('.run-status')?.innerText.includes(done);
      },
      [before, bg.status.succeeded],
      { timeout: 120000 },
    );
    await page.locator('.probability-image').waitFor({ timeout: 30000 });
  };
  const panelScroll = async (dy, steps = 10) => {
    await glide(200, 600);
    for (let i = 0; i < steps; i++) {
      await page.mouse.wheel(0, dy / steps);
      await sleep(120);
    }
  };

  const actions = {
    async home() {
      await page.goto(`${base}/`);
      await sleep(800);
      await glide(700, 400);
    },
    async 'home-scroll'() {
      for (let i = 0; i < 18; i++) {
        await page.mouse.wheel(0, 24);
        await sleep(110);
      }
    },
    async 'home-gpu'() {
      const heading = page.getByText(home.gpu?.title ?? 'Защо е нужна видеокарта').first();
      for (let i = 0; i < 70; i++) {
        const b = await heading.boundingBox();
        if (b && b.y < 330) break;
        await page.mouse.wheel(0, 30);
        await sleep(90);
      }
    },
    async 'open-map'() {
      await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'smooth' }));
      await sleep(900);
      await clickEl(page.getByText('Отвори картата').first());
      await page.getByLabel(bg.controls.landscape).waitFor({ timeout: 20000 });
      await sleep(1500);
    },
    async 'choose-kresna'() {
      const select = page.getByLabel(bg.controls.landscape);
      await overEl(select);
      await sleep(600);
      await select.selectOption('kresna');
      // Kresna opens in 3D where WebGL works. The storyboard shows the flat map, and clicks on it.
      const flat = page.getByRole('button', { name: bg.relief.flat });
      await flat.waitFor({ timeout: 10000 }).then(() => clickEl(flat), () => {});
      await page.locator('.landscape-extent').waitFor({ timeout: 20000 });
      await sleep(2500);
    },
    async ignition() {
      const e = await extent();
      await clickAt(e.x + e.width / 2, e.y + e.height / 2);
      await sleep(800);
    },
    async wind() {
      await overEl(page.getByLabel(bg.controls.speed));
      await page.getByLabel(bg.controls.speed).fill('6');
      await sleep(900);
      await overEl(page.getByLabel(bg.controls.direction));
      await page.getByLabel(bg.controls.direction).fill('225');
      await sleep(600);
    },
    async run() {
      await runAndWait();
      await glide(1500, 700);
    },
    async result() {
      const e = await extent();
      await glide(e.x + e.width * 0.4, e.y + e.height * 0.55, 40);
      await sleep(2500);
      await glide(e.x + e.width * 0.8, e.y + e.height * 0.5, 40);
    },
    async summary() {
      await panelScroll(260);
    },
    async time() {
      const play = page.getByRole('button', { name: bg.time.play });
      await play.scrollIntoViewIfNeeded();
      await sleep(500);
      await clickEl(play);
    },
    async opacity() {
      const slider = page.getByRole('slider', { name: bg.overlay.opacity });
      await slider.scrollIntoViewIfNeeded();
      await overEl(slider);
      await slider.focus();
      for (let i = 0; i < 6; i++) {
        await page.keyboard.press('ArrowLeft');
        await sleep(250);
      }
      await sleep(600);
      for (let i = 0; i < 6; i++) {
        await page.keyboard.press('ArrowRight');
        await sleep(250);
      }
    },
    async 'wind-east'() {
      await page.evaluate(() => document.querySelector('.controls, aside, [role=complementary]')?.scrollTo?.({ top: 0 }));
      await overEl(page.getByLabel(bg.controls.speed));
      await page.getByLabel(bg.controls.speed).fill('12');
      await sleep(600);
      await page.getByLabel(bg.controls.direction).fill('90');
      await sleep(900);
      await runAndWait();
    },
    async length() {
      const short = page.getByRole('radio', { name: new RegExp(bg.controls.lengthShort) });
      await clickEl(short);
      await sleep(600);
      await runAndWait();
      await sleep(1500);
      await clickEl(page.getByRole('radio', { name: new RegExp(bg.controls.lengthStandard) }));
    },
    async 'command-menu'() {
      await page.keyboard.press('Control+K');
      await sleep(1500);
      await page.keyboard.type('вятър', { delay: 140 });
      await sleep(1800);
      await page.keyboard.press('ArrowDown');
      await sleep(700);
      await page.keyboard.press('Escape');
    },
    async language() {
      const select = page.getByLabel(bg.language.label).first();
      await overEl(select);
      await select.selectOption('en');
      await sleep(3500);
      await page.getByLabel('Language').first().selectOption('bg');
      await sleep(1200);
    },
    async theme() {
      const toggle = page.getByRole('button', { name: /^Тема/ });
      for (let i = 0; i < 3; i++) {
        await clickEl(toggle);
        await sleep(2600);
      }
    },
    async 'error-outside'() {
      const e = await extent();
      await clickAt(Math.max(440, e.x - 140), e.y + 220);
      await sleep(3000);
      await clickAt(e.x + e.width / 2, e.y + e.height / 2);
      await sleep(800);
    },
    async synthetic() {
      const select = page.getByLabel(bg.controls.landscape);
      await overEl(select);
      await select.selectOption('synthetic-01');
      await page.locator('.landscape-extent').waitFor({ timeout: 20000 });
      await sleep(2000);
      const e = await extent();
      await clickAt(e.x + e.width / 2, e.y + e.height / 2);
      await sleep(600);
      await runAndWait();
    },
  };

  for (const shot of shotsFor(version)) {
    const start = now();
    const want = shot.seconds[String(version)];
    if (shot.kind === 'card') {
      await page.goto('about:blank');
      await page.setContent(cardHtml(shot.card));
    } else {
      const act = actions[shot.id];
      if (!act) throw new Error(`no action for shot ${shot.id}`);
      await act();
    }
    const left = start + want - now();
    if (left > 0) await sleep(left * 1000);
    cues.push({ start, end: now(), text: shot.caption });
    console.log(`${mmss(now())}  ${shot.id}`);
  }

  const total = now();
  const video = page.video();
  const models = new Set();
  for (const url of runUrls) {
    const manifest = await context.request.get(`${url}/manifest`);
    models.add(manifest.ok() ? (await manifest.json()).model_version : `HTTP ${manifest.status()}`);
  }
  await context.close();
  await browser.close();
  const raw = await video.path();
  if (models.size !== 1 || !models.has(storyboard.model_version)) {
    fs.rmSync(tmp, { recursive: true, force: true });
    throw new Error(`the captions describe model ${storyboard.model_version}, the recorded runs used: ${[...models].join(', ') || 'none'}`);
  }
  const name = `demo-${version}min`;
  const srt = path.join(outDir, `${name}.srt`);
  writeSrt(srt, cues);
  writeAss(path.join(outDir, `${name}.ass`), cues);
  const webm = path.join(outDir, `${name}.webm`);
  fs.copyFileSync(raw, webm);
  fs.rmSync(tmp, { recursive: true, force: true });

  encode(name);
  console.log(`recorded ${mmss(total)} -> ${path.relative(root, path.join(outDir, `${name}.mp4`))}`);
}

if (flag('--shotlist')) {
  writeShotlist();
} else if (flag('--reencode')) {
  // Rebuilds the .ass and the .mp4 from an existing recording (.webm and .srt in the output folder).
  const CR = String.fromCharCode(13);
  const LF = String.fromCharCode(10);
  for (const v of values('--version')) {
    const name = `demo-${v}min`;
    const text = fs.readFileSync(path.join(outDir, `${name}.srt`), 'utf8').split(CR).join('');
    const sec = (t) => {
      const [h, m, r] = t.split(':');
      const [s2, ms] = r.split(',');
      return Number(h) * 3600 + Number(m) * 60 + Number(s2) + Number(ms) / 1000;
    };
    const cues = text
      .trim()
      .split(LF + LF)
      .map((block) => {
        const [, times, ...lines] = block.split(LF);
        const [a1, b1] = times.split(' --> ');
        return { start: sec(a1) - 0.3, end: sec(b1) + 0.2, text: lines.join(' ') };
      });
    writeAss(path.join(outDir, `${name}.ass`), cues);
    encode(name);
  }
} else {
  const versions = values('--version').map(Number);
  if (!versions.length || versions.some((v) => ![3, 5, 10].includes(v))) {
    console.error('Usage: node scripts/docs/record_demo.mjs --version 3|5|10 [--version ...] | --shotlist');
    process.exit(2);
  }
  // The captions are burned in, so they must describe the model that this checkout's app runs.
  const config = fs.readFileSync(path.join(root, 'config/spread_model.yaml'), 'utf8');
  const live = config.match(/^model_version:\s*["']?([^"'\s#]+)/m)?.[1];
  if (live !== storyboard.model_version) {
    console.error(`The captions describe model ${storyboard.model_version}, but config/spread_model.yaml is ${live}.`);
    process.exit(1);
  }
  for (const v of versions) await record(v);
}
