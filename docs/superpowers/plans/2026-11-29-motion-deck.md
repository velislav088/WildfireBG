# Motion deck (T-091) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Bulgarian, offline, single-file HTML deck (`dist-docs/deck.html`) whose animations are the
real engine's output on the Kresna tile, plus its PDF, a speaker view, an in-deck simulation, a
private Artifact copy and a rebuilt `.pptx`.

**Architecture:** A Python bake runs `wildfire-sim` (CPU and CUDA) and writes compact binary data to
`dist-docs/deck-data/`. Hand-written classic scripts in `docs/presentation/deck/` (a small runtime, a
rendering library, one file per slide) read that data; all copy lives in one JSON file. A Python
build inlines `web/src/tokens.css`, the sources, the copy and the data into one HTML file. Node checks
(`node:test` for pure logic, Playwright from `web/node_modules` for the walk) prove it.

**Tech Stack:** Python 3.14 (numpy, rasterio, pytest), the C++17/CUDA engine, plain JavaScript
(Canvas 2D, one WebGL context, Web Workers), Node 24 `node:test`, Playwright (Chromium), python-pptx.

**Spec:** `docs/superpowers/specs/2026-11-29-motion-deck-design.md` (read it first; slide-by-slide
motion is in its storyline table and is not repeated here).

## Global Constraints

- Every number written as text on a slide or in the notes is a number of `docs/report/report.md` or
  `docs/report/bg/report.md`; legend ticks, timer and the D-key simulation are allowlisted.
- Banned of simulation output: "прогноза", "предсказание", "тревога", "валидиран/валидиране" (except in
  the fixed sentence "Слабо съвпадение, не валидиране").
- Ember (`--ember`) only for fire; viridis (stops of `web/src/map/colorRamp.ts`) only for burn
  probability; red (`--error`) only for errors and the planted-error numbers; jade for the tint.
- Colours, radii, shadows and the font come from `web/src/tokens.css`; deck-only tokens live in
  `docs/presentation/deck/deck.css` and use `light-dark()`. No text under 22 px at 1920 × 1080.
- One file, fully offline: no request other than `file:`/`data:`/`blob:`; `deck.html` ≤ 5 MB.
- 1920 × 1080 logical stage, scaled to fit with letterboxing in `--paper`.
- `prefers-reduced-motion: reduce` shows each build's final frame with no animation.
- Animations ≥ 50 fps on this laptop (RTX 5050, Windows 11, Edge or Chrome).
- Branch `docs/T-091-motion-deck`; Conventional Commits ≤ 72 characters; no `Co-Authored-By` and no AI
  attribution; SPDX `GPL-3.0-or-later` header on every new source file; nothing from `dist-docs/` or
  `data/landscapes/**.tif` committed; no change to `web/`, `api/`, `sim/`, `config/` or CI.
- Done by **2 December 2026**. If short of time, drop in this order: Task 15 (`.pptx`), Task 13
  (speaker view), Task 9's simulation part (keep the demo cue slide).

## Review Focus

1. **A projector that is not 16:9** (1280 × 800, 1024 × 768): the stage letterboxes and no text is
   clipped. Pinned in Task 3 (`walk at 4:3 and 16:10`).
2. **Fast or reversed clicking mid-animation** (→ five times quickly, then ← five times): the deck lands
   on the right build, no animation loops pile up. Pinned in Task 3 (`rapid navigation`).
3. **Theme switched while a canvas animates:** canvases redraw in the new theme (canvas pixels do not
   follow CSS). Pinned in Task 5 (`theme change redraws`), checked again per slide by the walk.
4. **Running inside the Artifact viewer** (iframe; `localStorage`, fullscreen and `window.open` may
   throw): the deck still runs without console errors. Pinned in Task 3 (`restricted environment`).
5. **Walking the deck more than once** (rehearsal, then the real talk): WebGL contexts are created
   once and reused, never one per slide (browsers drop contexts past about 16). Pinned in Task 5
   (`one webgl context`).

## File map

```
scripts/docs/
  bake_deck_data.py        engine runs -> dist-docs/deck-data/ (Task 1)
  test_bake_deck_data.py
  deck_facts.py            number and wording checks of copy.bg.json (Task 2)
  test_deck_facts.py
  deck_facts_allow.json    allowlisted numbers with the reason for each
  build_deck.py            inlines everything into dist-docs/deck.html (+ deck.pdf in Task 14) (Task 3)
  test_build_deck.py
  check_deck.mjs           Playwright walk: offline, both themes, sizes, screenshots, perf (Task 3)
  check_js_model.mjs       JS port vs engine counts (Task 9)
  build_pptx.py            rebuilt (Task 15)
docs/presentation/
  README.md                how to bake, build, check and present (Task 14)
  outline.md               updated to the new order (Task 14)
  deck/
    index.html             template with @-placeholders (Task 3)
    deck.css               deck tokens and layout (Task 3)
    copy.bg.json           all slide text and speaker notes (Tasks 2, 6-12)
    runtime.js             stage, navigation, builds, keys, theme (Task 3)
    lib/format.js          Bulgarian number formatting, count-up (Task 4)
    lib/anim.js            tweens, timelines, cancellation (Task 4)
    lib/raster.js          data decoding, viridis LUT, fire state, drawing (Task 5)
    lib/terrain.js         the one WebGL hillshade renderer (Task 5)
    lib/model.js           JS port of the spread model (Tasks 8, 9)
    sim.worker.js          the in-deck simulation worker (Task 9)
    slides/00-open.js ... slides/10-close.js, slides/b1-limits.js, b2-real.js, b3-fit.js (Tasks 6-12)
    speaker.js             speaker window (Task 13)
  test/                    node:test files for lib/*.js (Tasks 4, 5, 8)
agents/tasks/active/T-091-motion-deck.md   brief (Task 1)
checkpoints/2026-12-0x-claude-T-091-motion-deck.md   (Task 16)
```

All JavaScript files are classic scripts that attach to one global, `Deck` (`Deck.lib.*`,
`Deck.slide(...)`), and end with `if (typeof module !== 'undefined') module.exports = ...` so
`node:test` can load the pure ones.

---

### Task 1: Environment, brief and the data bake

**Files:**
- Create: `agents/tasks/active/T-091-motion-deck.md`, `scripts/docs/bake_deck_data.py`,
  `scripts/docs/test_bake_deck_data.py`
- Modify: `scripts/docs/requirements.txt` (add `numpy==2.5.4`, `rasterio==1.5.2`, `pytest`)

**Interfaces:**
- Produces `dist-docs/deck-data/` (all little-endian, row-major, 512 × 512 unless stated):
  - `meta.json`: `{rows, cols, cell_size_m, bounds_utm, ignition:{row:247,col:262}, wind:{speed_ms:6,toward_deg:225}, demo:{seed:42,size:500,max_steps:400,device,runtime_ms}, fuel:{code:{name,burn_steps}}, time_step_s:12, members:[k...], thumbs:{n:48,size:128}, equivalence:{row:256,col:256,speed_ms:6,toward_deg:45,seeds:[11,22,33],burned:[...],max_diff:[...],cpu_ms:[...],gpu_ms:[...],gpu_name}, scar:{rings:[[[row,col],...],...], area_ha}, sources:{...}}`
  - `elevation.f32`, `fuel.u8`
  - `demo_counts.u16` (burn counts 0..500 of the demo run), `demo_arrival.f32` (mean step, −1 never)
  - `member_{k}.i16` for k in 0, 1, 2 (arrival step of that single member, −1 never)
  - `thumbs.u8`: 48 masks of 128 × 128 (1 = burned; max-pooled 4 × 4), members 0..47
  - `equiv_cpu.u16`, `equiv_gpu.u16` (counts for seed 11), and `check20_counts.u16` (demo request with
    `size: 20`, CPU) for Task 9
- Functions (pure, tested): `member_seed(seed: int, k: int) -> int` (`(seed + k * 0x9E3779B97F4A7C15) % 2**64`);
  `scar_rings_to_grid(geojson: dict, manifest: dict) -> list[list[tuple[float, float]]]`;
  `max_pool(mask: np.ndarray, factor: int) -> np.ndarray`; `counts_from_probability(p: np.ndarray, n: int) -> np.ndarray[uint16]`.
- CLI: `python scripts/docs/bake_deck_data.py --engine <exe> --cuda-engine <exe> --landscape data/landscapes/kresna --out dist-docs/deck-data`

- [ ] **Step 1: Set up.** Copy `elevation.tif` and `fuel.tif` from
  `C:\Users\Gigabyte\Projects\WildfireBG-M07-demo\data\landscapes\kresna\` into
  `data/landscapes/kresna/` (their SHA-256 match the tracked manifest). Create `.venv` and
  `pip install -r scripts/docs/requirements.txt`. Build a CUDA engine:
  `cmake -S sim -B sim/build-cuda -DWILDFIRE_ENABLE_CUDA=ON -DWILDFIRE_BUILD_TESTS=OFF` then
  `cmake --build sim/build-cuda --config Release`; and a CPU engine in `sim/build` the same way without
  the CUDA option. Create the Linear issue (team WIL, project "WildfireBG: tournament build", docs lane
  and agent labels, state In Progress) and write the brief from the spec's goals and this plan's tasks.
- [ ] **Step 2: Write the failing tests**

```python
def test_member_seed_matches_derive_seed_rule():
    assert member_seed(42, 0) == 42
    assert member_seed(42, 1) == 42 + 0x9E3779B97F4A7C15
    assert member_seed(2**64 - 1, 1) == (2**64 - 1 + 0x9E3779B97F4A7C15) % 2**64

def test_scar_rings_fall_on_the_grid_and_match_the_reported_area():
    rings = scar_rings_to_grid(load_geojson(), load_manifest())
    assert all(0 <= r < 512 and 0 <= c < 512 for ring in rings for r, c in ring)
    assert abs(polygon_area_cells(rings) * 0.09 - 2175.6) / 2175.6 < 0.03   # 30 m cell = 0.09 ha

def test_max_pool_keeps_any_burned_cell():
    m = np.zeros((8, 8), np.uint8); m[5, 6] = 1
    assert max_pool(m, 4).tolist() == [[0, 0], [0, 1]]

@needs_engine
def test_single_member_runs_reproduce_the_ensemble():   # 8 runs of size 1 == one run of size 8
    assert (sum_of_single_member_masks(seed=42, n=8) == ensemble_counts(seed=42, size=8)).all()

@needs_cuda_engine
def test_equivalence_case_is_the_reported_one():
    eq = bake_equivalence(...)
    assert eq["burned"] == [58210, 59165, 58392] and eq["max_diff"] == [0, 0, 0]
```

`needs_engine`/`needs_cuda_engine` skip when the executables or the Kresna rasters are absent. The
two engine tests use `max_steps: 400`.

- [ ] **Step 3: Run** `python -m pytest scripts/docs/test_bake_deck_data.py -v`. Expected: FAIL (module missing).
- [ ] **Step 4: Implement** `bake_deck_data.py`. Engine runs go through temporary directories with
  `request.json` as in `docs/engine-interface.md`; read outputs with rasterio; project the scar with
  `rasterio.warp.transform` from EPSG:4326 to the manifest CRS, then to (row, col) with the manifest's
  `bounds.utm` and `cell_size_m`. Area by the shoelace formula on grid rings (outer rings minus holes).
- [ ] **Step 5: Run the tests** (expected PASS, engine tests not skipped), then run the CLI and check that
  `dist-docs/deck-data/` holds every file above and `du -sh` is under 4 MB.
- [ ] **Step 6: Commit** `feat(docs): bake engine data for the motion deck` (brief, script, tests, requirements).

### Task 2: Copy file and the facts check

**Files:**
- Create: `docs/presentation/deck/copy.bg.json`, `scripts/docs/deck_facts.py`,
  `scripts/docs/test_deck_facts.py`, `scripts/docs/deck_facts_allow.json`

**Interfaces:**
- `copy.bg.json`: `{"slides": [{"id": "open", "seconds": 30, "title": "...", "text": {"<key>": "..."}, "notes": "..."}]}`
  with ids `open, problem, ensemble, model, demo, system, gpu, kresna, engineering, limits, close, b1, b2, b3`
  in that order. Slides read text only through `ctx.copy.text.<key>`.
- `deck_facts.py`: `numbers_in_bg(text: str) -> list[float]` (BG convention: space or U+00A0/U+202F
  thousands, comma decimal, ranges with "–"); `numbers_in_en(text: str) -> list[float]` (comma
  thousands, dot decimal); `check(copy: dict, report_en: str, report_bg: str, allow: dict) -> list[str]`
  (messages; empty means pass); CLI exits 1 when `check` returns anything.

- [ ] **Step 1: Write the failing tests**

```python
def test_bulgarian_numbers_parse():
    assert numbers_in_bg("2 175 ха и 0,70; 9,8–13,4×") == [2175, 0.70, 9.8, 13.4]

def test_english_numbers_parse():
    assert numbers_in_en("2,175.6 ha, 0.16 to 0.23") == [2175.6, 0.16, 0.23]

def test_number_not_in_report_fails():
    msgs = check(copy_with("open", "Изгоряха 3 000 ха"), REPORT_EN, REPORT_BG, {})
    assert any("3000" in m and "open" in m for m in msgs)

def test_allowlisted_number_passes():
    assert check(copy_with("open", "стъпка 3"), "", "", {"numbers": {"3": "step label"}}) == []

def test_banned_word_fails_but_fixed_sentence_passes():
    assert check(copy_with("kresna", "Моделът е валидиран"), "", "", {})
    assert check(copy_with("kresna", "Слабо съвпадение, не валидиране"), "", "", {}) == []

def test_real_deck_copy_passes():     # the gate every slide task runs
    assert check(load_copy(), read("docs/report/report.md"), read("docs/report/bg/report.md"), load_allow()) == []
```

- [ ] **Step 2: Run** `python -m pytest scripts/docs/test_deck_facts.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `deck_facts.py`; integers 0–10 and the years 2017 and 2026 are allowed by
  default; every other allowlist entry carries a reason string. Start `copy.bg.json` with the fourteen
  ids, empty `text` and the notes moved from the current `build_pptx.py`, re-cut to the new order.
- [ ] **Step 4: Run the tests.** Expected: PASS.
- [ ] **Step 5: Commit** `feat(docs): add the deck copy file and its facts check`.

### Task 3: Runtime, stage and the single-file build

Invoke `frontend-design:frontend-design` once before this task; its guidance applies to Tasks 3-12.

**Files:**
- Create: `docs/presentation/deck/index.html`, `deck.css`, `runtime.js`, `scripts/docs/build_deck.py`,
  `scripts/docs/test_build_deck.py`, `scripts/docs/check_deck.mjs`

**Interfaces:**
- `Deck.slide({ id, builds, mount(el: HTMLElement, ctx) -> { show(build: number, opts: { instant: boolean }): void, leave(): void, onTheme?(): void } })`
  registers a slide; `builds` ≥ 1; `show` is idempotent for a build and must reach that build's final
  frame at once when `instant` is true.
- `ctx`: `{ copy, data, meta, theme(): 'light'|'dark', reduced: boolean, anim, raster, terrain }`.
- `Deck.state() -> { slide: number, build: number, theme: 'light'|'dark', loops: number }` and
  `Deck.go(slide, build)`, used by the walk.
- Keys: → ↓ Space PageDown next; ← ↑ PageUp previous; Home/End; digits then Enter jump; T theme; S
  speaker (Task 13); F fullscreen; B blank; R replay; D simulation (Task 9); Esc closes overlays.
  URL hash `#/<slide>.<build>` follows the state.
- `build_deck.py --data dist-docs/deck-data --out dist-docs/deck.html`: replaces `<!-- @tokens -->`
  (`web/src/tokens.css`), `<!-- @css -->`, `<!-- @copy -->` (JSON in `<script type="application/json" id="copy">`),
  `<!-- @data -->` (each file as base64 in `<script type="application/octet-stream" id="data:<name>">`),
  `<!-- @scripts -->` (lib, runtime, slides in name order, each in its own `<script>`).
- `check_deck.mjs [--slide <id>] [--sizes 1920x1080,1280x720,1280x800,1024x768] [--reduced] [--perf]`:
  opens the file with every non-`file:`/`data:`/`blob:` request aborted and recorded; walks every
  build in light and dark; saves `dist-docs/deck-shots/<size>/<theme>/<slide>.<build>.png`; exits 1 on
  a console error, a page error, a blocked request, a stage outside the viewport, or any text element
  with `scrollWidth > clientWidth`.

- [ ] **Step 1: Write the failing tests.** `test_build_deck.py`: output exists, size ≤ 5 MB, contains no
  `http://` or `https://` outside the copy and the SPDX comment, contains one `data:` script per baked
  file, and every slide id of `copy.bg.json`. `check_deck.mjs` assertions, as named cases:
  `navigation` (Space ×(builds of slide 0) lands on slide 1 build 0), `rapid navigation` (→ ×5 within
  100 ms then ← ×5 gives `{slide:0, build:0}` and `loops ≤ 1`), `theme key` (T flips `theme` and
  `<html data-theme>`; reload keeps it), `reduced motion` (with `--reduced`, `loops` stays 0 on every
  build), `walk at 4:3 and 16:10`, `restricted environment` (an init script makes `localStorage`
  and `window.open` throw and `requestFullscreen` reject; F, T and S cause no console error).
- [ ] **Step 2: Run** `python -m pytest scripts/docs/test_build_deck.py` and
  `node scripts/docs/check_deck.mjs`. Expected: FAIL.
- [ ] **Step 3: Implement** `index.html`, `deck.css` (deck tokens: type scale hero 120 / title 64 /
  lead 40 / body 32 / caption 22 px, stage margins, `--deck-char`, `--deck-front`), `runtime.js` (stage
  scale by CSS transform; builds; keyboard; theme with `localStorage` in try/catch, system default;
  reduced motion via `matchMedia`; loop counter fed by `Deck.lib.anim`), `build_deck.py`,
  `check_deck.mjs` (Playwright from `web/node_modules`, as `build_pdf.mjs` loads it; run `npm ci` in
  `web/` first). Register one placeholder slide per copy id so the walk has something to walk.
- [ ] **Step 4: Run both checks.** Expected: PASS.
- [ ] **Step 5: Commit** `feat(docs): add the deck runtime and single-file build`.

### Task 4: Formatting and animation library

**Files:** Create `docs/presentation/deck/lib/format.js`, `lib/anim.js`,
`docs/presentation/deck/test/format.test.js`, `test/anim.test.js`

**Interfaces:**
- `format.bg(value: number, decimals = 0) -> string` (U+202F thousands separator, comma decimal);
  `format.range(a, b, decimals) -> string` ("9,8–13,4").
- `anim.tween({ from, to, ms, ease, onUpdate }) -> Promise<void>`; `anim.timeline(steps: Array<() => Promise>) -> { done: Promise, cancel(): void }`;
  `anim.loop(fn: (t: number) => boolean | void) -> { stop(): void }`; `anim.cancelAll()`;
  `anim.active() -> number`; `anim.ease.out`, `anim.ease.inOut`; when `Deck.reduced`, `tween` jumps to `to`.

- [ ] **Step 1: Write the failing tests**

```js
test('bulgarian number format', () => {
  assert.equal(format.bg(2175), '2\u202F175');
  assert.equal(format.bg(0.7, 2), '0,70');
  assert.equal(format.range(9.8, 13.4, 1), '9,8–13,4');
});
test('cancelAll stops every loop', () => {
  anim.loop(() => {}); anim.loop(() => {});
  anim.cancelAll();
  assert.equal(anim.active(), 0);
});
test('reduced motion jumps to the end', async () => {
  let v; globalThis.Deck = { reduced: true };
  await anim.tween({ from: 0, to: 10, ms: 1000, onUpdate: x => { v = x; } });
  assert.equal(v, 10);
});
```

- [ ] **Step 2: Run** `node --test docs/presentation/deck/test/`. Expected: FAIL.
- [ ] **Step 3: Implement** both files (`requestAnimationFrame` with a `setTimeout` fallback in Node).
- [ ] **Step 4: Run.** Expected: PASS. Wire `runtime.js` to call `anim.cancelAll()` on every navigation.
- [ ] **Step 5: Commit** `feat(docs): add deck formatting and animation helpers`.

### Task 5: Raster and terrain rendering

**Files:** Create `lib/raster.js`, `lib/terrain.js`, `test/raster.test.js`

**Interfaces:**
- `raster.decode(name: string) -> TypedArray` (from the `data:` scripts; type by extension).
- `raster.viridis(p: number) -> [r, g, b, a]`, identical to `colorRamp` of `web/src/map/colorRamp.ts`
  (same five stops, `[0,0,0,0]` at 0).
- `raster.fireState(arrival: number, burnSteps: number, t: number) -> 0 | 1 | 2` (0 unburned or not yet,
  1 burning while `arrival ≤ t < arrival + burnSteps`, 2 burned after; `arrival < 0` is always 0).
- `raster.drawFire(ctx2d, arrival: Int16Array|Float32Array, fuel: Uint8Array, burnSteps: number[], t: number, colours)`,
  `raster.drawProbability(ctx2d, counts: Uint16Array, n: number, alpha: number)`,
  `raster.drawMask(...)`, `raster.drawRings(ctx2d, rings, style)`.
- `terrain.get() -> { canvas, render({ azimuthDeg, altitudeDeg, exaggeration, theme }) }`: one WebGL
  context for the whole deck, created on first use from `elevation.f32`; slides draw it into their own
  2D canvas with `drawImage`. Light and dark use the sage scale (light: sage 2 to sage 8; dark: sage 1
  to sage 6).

- [ ] **Step 1: Write the failing tests**

```js
test('viridis matches the app ramp', () => {
  assert.deepEqual(raster.viridis(0), [0, 0, 0, 0]);
  assert.deepEqual(raster.viridis(1), [253, 231, 37, 255]);
  assert.deepEqual(raster.viridis(0.5), [33, 145, 140, 255]);
});
test('fire state follows arrival and burn steps', () => {
  assert.equal(raster.fireState(-1, 8, 100), 0);
  assert.equal(raster.fireState(10, 8, 9), 0);
  assert.equal(raster.fireState(10, 8, 10), 1);
  assert.equal(raster.fireState(10, 8, 18), 2);
});
```

Add to `check_deck.mjs`: `one webgl context` (walk all slides twice; a counter wrapped around
`HTMLCanvasElement.prototype.getContext` sees at most one `webgl`/`webgl2` context) and
`theme change redraws` (on a slide with a canvas, T changes the pixel at the stage's top-left
content corner).

- [ ] **Step 2: Run** the node tests. Expected: FAIL.
- [ ] **Step 3: Implement** both files. The terrain shader computes the normal from elevation with the
  cell size of `meta.json` and a Lambert term; the light sweeps by `azimuthDeg`.
- [ ] **Step 4: Run** node tests and `check_deck.mjs`. Expected: PASS.
- [ ] **Step 5: Commit** `feat(docs): add raster and terrain rendering for the deck`.

### Tasks 6-12: The slides

Every slide task follows the same five steps, so they are listed once here; each task below gives
only what is specific to it.

- [ ] **Step 1:** Write the slide's Bulgarian copy and notes into `copy.bg.json` from
  `docs/presentation/outline.md`, `docs/report/bg/report.md` and `docs/presentation/qa.md`.
- [ ] **Step 2:** Run `python -m pytest scripts/docs/test_deck_facts.py -v`. Expected: PASS (fix copy, never the report).
- [ ] **Step 3:** Implement the slide file per the spec's storyline row and the specifics below.
- [ ] **Step 4:** Build (`python scripts/docs/build_deck.py`), run
  `node scripts/docs/check_deck.mjs --slide <id> --perf` (PASS, every build ≥ 50 fps), then look at
  every screenshot in both themes at 1920 × 1080 and fix what reads poorly from three metres away.
- [ ] **Step 5:** Commit `feat(docs): add the <id> slide`.

### Task 6: Opening and close (`00-open.js`, `10-close.js`)

- Open, 3 builds: (1) terrain fades in under a sweeping light (azimuth 250° → 315°); (2) an ember dot
  drops at (247, 262) and `member_0.i16` spreads as fire at about 40 steps per second; (3) the title
  "Къде ще отиде огънят?" and the project name (from `docs/report/bg/project.json`) settle in.
- Close, 2 builds: (1) the same fire runs to its end and leaves only char; (2) the QR code
  (`docs/brochure/qr-github.svg`, inlined) and "Благодаря. Въпроси?" with the repository address.

### Task 7: The problem (`01-problem.js`)

- 3 builds: (1) the view eases to the scar's bounding box; (2) the scar outline draws itself
  (stroke-dash) and fills with a hatch, not a colour; (3) "2 175 ха" counts up, with the source line
  "Реконструкция от Sentinel-2, 22 август и 1 септември 2017".

### Task 8: One fire is not an answer (`02-ensemble.js`) and the model rules (`03-model.js`)

- `lib/model.js` (pure, tested in `test/model.test.js`): `ignitionP({ base, moisture, speed, towardDeg, n, tanS, cap }) -> number`
  following `sim/include/wildfire/model.hpp` term by term. Tests:
  `ignitionP({base:0.45, moisture:0.3, speed:0, towardDeg:0, n:0, tanS:0, cap:0.95}) === 0.135` (to 1e-12);
  with `speed:6, towardDeg:0, n:0` the value is `0.135 * Math.exp(0.42)` and rounds to 0,21;
  a diagonal neighbour downwind uses `cos θ = 1/√2·(east+north)` as the header does.
- Ensemble, 4 builds: (1) `member_0` spreads; (2) `member_1` spreads in the same place; (3) the 48
  thumbnails fill a grid; (4) they fly into one map that turns into `demo_counts` in viridis with the
  legend and "350 от 500 → 0,70".
- Model, 3 builds: (1) a 3 × 3 block with a burning centre and its eight attempts; (2) the formula
  assembles term by term; (3) wind ramps 0 → 6 m/s and the labels follow `ignitionP` live (0,135 →
  0,21); then an uphill neighbour's value grows.

### Task 9: Live demo cue and the in-deck simulation (`04-demo.js`, `lib/model.js`, `sim.worker.js`, `check_js_model.mjs`)

- Demo slide, 1 build: the app's 1-2-3 sequence (outlined, ember ring, filled) as "точка → вятър → карта".
- `model.js` adds `runMember({ elevation, fuel, rows, cols, cellSize, config, ignition, wind, seed, member, maxSteps }) -> Int16Array`
  (arrival steps), porting `engine_cpu.cpp` exactly: countdown first, then draws for still-burning
  cells, ignitions at the end of the step, draws only when `p > 0`, the counter-based draw of
  `model.hpp` with 64-bit arithmetic on two uint32 halves (`mix64Pair(hi, lo) -> [hi, lo]`).
  Test against a BigInt reference: `mix64`, `derive_seed` and `counter_uniform` agree on 1 000 random inputs.
- `check_js_model.mjs`: runs the port with the demo request at `size: 20` and compares to
  `check20_counts.u16`; PASS when the largest probability difference is ≤ 0.01 (the project's CPU-GPU
  tolerance); it prints how many cells are identical.
- Key D opens an overlay: terrain, click to ignite, wind speed and direction controls, Run; members
  are split over `min(4, navigator.hardwareConcurrency)` workers (200 members by default) and the
  viridis map fills in as members finish. A permanent caption says it is a copy of the model in the
  browser and not the engine.

### Task 10: Distributed system (`05-system.js`)

- 4 builds as in the spec, drawn in SVG with the app's material, radii and the tint for moving jobs.
  Copy follows `docs/report/bg/report.md` section 4.4 (lines 84-92) word for word in meaning: REST API
  (FastAPI), PostgreSQL queue, `SELECT … FOR UPDATE SKIP LOCKED`, the lock deadline, the engine as a
  separate process, `--device cpu|cuda`. Two worker boxes are labelled "работник" only; no machine
  names or counts that the report does not state.

### Task 11: CPU first, then GPU (`06-gpu.js`) and Kresna 2017 (`07-kresna.js`)

- GPU, 4 builds: (1) `equiv_cpu` and `equiv_gpu` fill side by side, the GPU panel at `cpu_ms / gpu_ms`
  of `meta.equivalence` time-lapsed; (2) their difference map, all zero, with "15 / 15" and "максимална
  разлика 0"; (3) "умишлена грешка 5 % → 0,16–0,23" in `--error`, as numbers only; (4) "9,8–13,4×" and
  "1 512 изпълнения: 241 с на видеокартата, 2 172 с на процесора".
- Kresna, 4 builds: (1) `demo_counts` in viridis over the terrain with its legend; (2) the scar rings
  over it in ink with a hatch; (3) a bracket between the ignition and the scar with "около 1 км";
  (4) three bars, 0,00 / 0,11 / 0,23, each with its meaning, and "Слабо съвпадение, не валидиране".

### Task 12: Engineering, limits and the backups (`08-engineering.js`, `09-limits.js`, `b1-limits.js`, `b2-real.js`, `b3-fit.js`)

- Engineering, 2 builds: (1) four count-ups 90 / 216 / 97 / 58 with their test kinds; (2) security
  and standards rows (the current deck's slide 9 content).
- Limits, 2 builds: limits, then what comes next (report section 9).
- Backups, 1 build each, reachable by End and by number: the current deck's two backup slides, and
  the fit of `docs/model/validation.md` (1 512 runs, 0,23, "нагласяне, не проверка").

### Task 13: Speaker view (`speaker.js`)

**Interfaces:** key S calls `window.open('', 'deck-speaker')` and writes the speaker document into it;
the two windows talk with `postMessage` through `window.opener` (works from `file:`).
Messages `{type:'state', slide, build}` and `{type:'go', slide, build}`.

- [ ] **Step 1: Write the failing check cases** in `check_deck.mjs`: `speaker follows` (open with S;
  → in the deck moves the speaker's current slide), `speaker drives` (→ in the speaker moves the
  deck), `speaker reopens` (close it, press S again, both still in sync), and the restricted case of
  Task 3 still passes.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement:** the current slide's notes in 28 px, the next slide's title, the elapsed
  time against `sum(seconds)` of `copy.bg.json` and against the slide's own budget, all in deck tokens.
- [ ] **Step 4: Run.** Expected: PASS.
- [ ] **Step 5: Commit** `feat(docs): add the deck speaker view`.

### Task 14: PDF, documents, Artifact and the full check

**Files:** Modify `scripts/docs/build_deck.py` (add `--pdf`), `docs/presentation/outline.md`;
Create `docs/presentation/README.md`

- [ ] **Step 1:** Add a test to `test_build_deck.py`: with `--pdf`, `dist-docs/deck.pdf` exists and its
  page count equals the number of slides (pymupdf). Run: FAIL.
- [ ] **Step 2:** Implement: Playwright prints `deck.html?print` where the runtime lays every slide out
  at its final build, one page each, 1920 × 1080. Run: PASS.
- [ ] **Step 3:** Rewrite `outline.md` to the new order and timings (from `copy.bg.json`), and write
  `README.md`: how to bake, build, check and present, the keys, the pre-presentation checklist
  (run `check_deck.mjs --perf` on this laptop, both themes on the real projector, USB copy).
- [ ] **Step 4:** Run everything: the pytest files, `node --test docs/presentation/deck/test/`,
  `node scripts/docs/check_js_model.mjs`, and `node scripts/docs/check_deck.mjs --perf --reduced`
  at all four sizes. Expected: all PASS.
- [ ] **Step 5:** Publish `dist-docs/deck.html` as a private Claude Artifact (call the Artifact
  quickstart first), open it once and check slides 0, 2 and 7 render there.
- [ ] **Step 6: Commit** `docs(presentation): add the deck pdf, readme and new outline`.

### Task 15: Rebuild the `.pptx` (dropped first if short of time)

- [ ] **Step 1:** Add `test_build_pptx.py`: the deck has one slide per `copy.bg.json` entry, every
  slide's notes equal that entry's `notes`, and no text run contains "[TODO]". Run: FAIL.
- [ ] **Step 2:** Change `build_pptx.py` to read `copy.bg.json`, use the final-build screenshots of
  `dist-docs/deck-shots/1920x1080/light/` as each slide's picture, with the title and key text as
  editable text boxes in the deck colours (light), and the system font fallback Arial. Run: PASS.
- [ ] **Step 3: Commit** `docs(presentation): rebuild the pptx from the motion deck`.

### Task 16: Pull request and checkpoint

- [ ] **Step 1:** Write `checkpoints/2026-12-0x-claude-T-091-motion-deck.md` in the format of the
  latest checkpoint.
- [ ] **Step 2:** Push the branch and open the PR: title `docs(presentation): build the motion deck`,
  body with what it is, how to build it, the checks run with their results, and the Linear id of this
  task's issue only. It is documentation and scripts only, so it merges on green checks.
- [ ] **Step 3:** Move the Linear issue to In Review and copy `deck.html`, `deck.pdf` and the `.pptx`
  to the package folder the maintainer names.
