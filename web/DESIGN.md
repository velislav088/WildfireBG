# WildfireBG web design

Design record for the map app. Version 3 (T-057, Linear WIL-97, 13 November 2026) replaces the
visual system of version 1 (T-041, "a cartographer's field sheet"). The interaction layer and the
performance budget of version 2 are kept and are at the end of this file. Tokens live in
[`src/tokens.css`](src/tokens.css); rules that use them are in [`src/styles.css`](src/styles.css);
this file says what they are and why. `npm run check:tokens` fails when `styles.css` contains a raw
colour (hex, a colour function or a named colour), font size, space or radius in any unit (including
`%`, `vh` and `rem`), or a custom property that holds one. Its own tests
(`scripts/check-tokens.test.mjs`) cover each kind, so the system cannot drift.

## The system

- **Design language: Apple's Human Interface Guidelines, applied to the web.** The reference
  product is Apple Maps on the web. From the guidelines the app takes the semantic colour roles
  (label, secondary and tertiary label, separator, fill, tint), materials, large continuous
  corners, the type hierarchy, an 8-point space grid and 44-point targets. The map fills the
  window, the controls float over it in one translucent panel, and a phone gets a bottom sheet.
- **Colour system: Radix Colors 3.0.0** (MIT, Copyright (c) 2022 WorkOS). Each scale has twelve
  steps with a fixed role: 1 and 2 backgrounds, 3 to 5 component backgrounds, 6 to 8 borders,
  9 and 10 solid fills, 11 and 12 text. Light and dark values are matched by the authors. Five
  scales are copied into `tokens.css` as sRGB values, with `light-dark()` holding both themes in
  one declaration. There is no runtime dependency.
- **What is not copied.** Apple's fonts, icons, logos and screenshots are licensed for Apple
  platforms only. The app uses the system font stack and its own icons.
- **What stays from version 1.** The one bold element is fire: **ember is used only for the
  ignition point and a run in progress.** The burn-probability colours (viridis,
  `src/map/colorRamp.ts`) are data and never appear in the chrome. The three steps stay a numbered
  sequence, because they are one: outlined (to do), ember ring (next), filled (done).

## Colour

Raw scales are in `tokens.css` (`--sage-1` to `--blue-12`). Components use the semantic tokens.

| Scale  | Role                                      |
| ------ | ----------------------------------------- |
| sage   | Neutral: a grey with a faint green tint   |
| jade   | The tint: actions, done steps, the slider |
| orange | Fire: ember                               |
| red    | Errors                                    |
| blue   | Keyboard focus                            |

| Token                    | Light / dark source                 | Apple role                  | Used for                               |
| ------------------------ | ----------------------------------- | --------------------------- | -------------------------------------- |
| `--paper`                | sage 2                              | system background           | Page, behind the map                   |
| `--surface`              | sage 2                              | secondary system background | Phone sheet, menus, toast, map buttons |
| `--material`             | sage 2 at 78 %, blurred             | regular material            | The floating panel on a wide screen    |
| `--field`                | sage 1                              | tertiary system background  | Inputs and options                     |
| `--ink`                  | sage 12                             | label                       | Text                                   |
| `--ink-2`                | sage 11 mixed 45 % toward sage 12   | secondary label             | Supporting text                        |
| `--ink-3`                | sage 11                             | tertiary label              | Small text                             |
| `--rule`                 | sage 6                              | separator                   | Hairlines                              |
| `--field-border`         | sage 9                              | opaque separator            | Control edges (3:1 against the field)  |
| `--fill`, `--fill-hover` | sage 3, sage 4                      | quaternary fill             | Keys, the active command row, hover    |
| `--action`               | jade 11                             | tint                        | Run button, done steps, slider         |
| `--action-hover`         | jade 12                             |                             | Run button on hover                    |
| `--action-ink`           | jade 1                              |                             | Text on the tint                       |
| `--action-text`          | jade 11 mixed 40 % toward jade 12   |                             | The tint as text                       |
| `--ember`                | orange 11 (light), orange 10 (dark) |                             | Ignition point, progress               |
| `--ember-text`           | ember mixed 35 % toward orange 12   |                             | Ember as text                          |
| `--error`, `--error-bg`  | red 11, red 2                       | system red                  | Error message                          |
| `--focus`                | blue 11                             | focus ring                  | Keyboard focus (3 px ring and a halo)  |

Contrast, measured with the WCAG formula on the token pairs (`light / dark`):

| Pair                                           | Ratio               | Needs |
| ---------------------------------------------- | ------------------- | ----- |
| `--ink` on `--surface`                         | 15.5 / 15.2         | 4.5   |
| `--ink-2` on `--surface`                       | 9.1 / 11.2          | 4.5   |
| `--ink-3` on `--surface`, `--field`, `--fill`  | 5.2 / 7.6 or better | 4.5   |
| `--action-ink` on `--action`                   | 4.6 / 10.1          | 4.5   |
| `--action-text`, `--ember-text` on `--surface` | 5.5 or better       | 4.5   |
| `--error` on `--error-bg`                      | 4.9 / 8.6           | 4.5   |
| `--focus` on `--surface`                       | 4.5 / 8.4           | 3     |
| `--field-border` on `--field`                  | 3.3 / 3.6           | 3     |
| `--ember` on `--surface`                       | 4.3 / 7.0           | 3     |

The panel is translucent, so text on it sits on a blend of the panel and the map. At 78 % opacity
the darkest and lightest map tiles move the measured ratios by less than 0.3. The Playwright suite
runs axe in the light theme (`accessibility.e2e.ts`) and the dark theme (`design.e2e.ts`) in both
languages, with no violations.

### Themes

The app follows the system. The button in the masthead steps through System, Light and Dark
(`src/ui/theme.ts`). The choice is kept in `localStorage` inside try/catch. "System" sets nothing,
so the CSS follows `prefers-color-scheme` without any script. A saved light or dark choice is
applied by a three-line script in `index.html` before the first paint, so the page does not flash.
If a Content-Security-Policy is ever added, that script needs its hash in `script-src`. The
base map is dimmed, not inverted, in dark: inverted OpenStreetMap tiles turn forests purple, and
the overlay pane keeps its own colours.

## Type

The system font: San Francisco on Apple devices, Segoe UI on Windows, Roboto on Android. All have
full Cyrillic, so Bulgarian is set in the same family as English with no font to download. Figures
use tabular numerals, so coordinates and values do not jitter. Titles are set slightly tighter
(`--tracking-title`), as SF Display is.

| Token        | Size  | Used for                           |
| ------------ | ----- | ---------------------------------- |
| `--text-2xs` | 11 px | Attribution                        |
| `--text-xs`  | 12 px | Notes, key caps, group captions    |
| `--text-sm`  | 13 px | Field labels, summary rows         |
| `--text-md`  | 15 px | Body                               |
| `--text-lg`  | 17 px | Step titles, the run state         |
| `--text-xl`  | 22 px | The wordmark, the panel title      |
| `--text-2xl` | 28 px | Reserved for the home page (T-058) |

## Space, radius, material

- **Space:** 4, 8, 12, 16, 24 and 32 px (`--space-1` to `--space-6`), plus 2 px (`--space-0`) for
  tight pairs. `--hit-slop` (6 px) is the extra touch area around small controls.
- **Radius:** larger for larger and more movable surfaces. 6 px keys and skeletons, 10 px fields
  and buttons, 14 px the run button and the toast, 20 px the panel, the phone sheet and the command
  menu, and `--radius-round` (50 %) for circles: markers, dots and the crosshair. Where `corner-shape: squircle` is supported, the corners are continuous, as on Apple
  devices.
- **Material:** the panel blurs the map behind it (`--blur`, 24 px, with saturation). It becomes
  solid where blur is unsupported and under `prefers-reduced-transparency`. On a phone the sheet is
  always solid: a blurred sheet over a moving map costs frames.
- **Targets:** every control is at least 44 by 44 px (T-021).

## Layout

```
Desktop (> 760 px)                          Phone (≤ 760 px)
┌─────────────────────────────────────┐     ┌───────────────────┐
│ ╭──────────────╮                    │     │ masthead + tools  │
│ │ masthead     │   map, full-bleed  │     ├───────────────────┤
│ ├──────────────┤                    │     │       map         │
│ │ sheet        │                    │     │     (52 dvh)      │
│ │  1 Landscape │                    │     ╭───────────────────╮
│ │  2 Ignition  │                    │     │ ── sheet          │
│ │  3 Wind      │                    │     │  1 2 3, Run,      │
│ │  Run, result │                    │     │  status, result   │
│ ╰──────────────╯                    │     ├───────────────────┤
├─────────────────────────────────────┤     │ attribution       │
│ attribution (full width)            │     └───────────────────┘
└─────────────────────────────────────┘
```

**Desktop.** The map fills the window above the attribution. One 384 px panel floats 12 px from the
edge, above the map, holding the masthead and the sheet. Only the sheet scrolls. The zoom buttons
sit beside the panel. A landscape is framed in the part of the map the panel leaves free
(`framing()` in `MapView.tsx`), so it is not centred behind the panel. That part has **one
centre**: framing centres a landscape on it, the keyboard crosshair is drawn on it (`left: calc(50% + var(--panel-edge) / 2)`),
and Enter or Space on the focused map chooses it (`unobscuredCentre()`). A test checks the three
agree at 780, 900 and 1280 px (`e2e/layout.e2e.ts`). When a result or an error
appears the sheet scrolls it into view; focus does not move.

**Phone.** The map comes first and the sheet overlaps its lower edge with a grabber and rounded
top. The panel element is only a wrapper there (`display: contents`). No horizontal scroll at
360 px.

**DOM order** is the panel (masthead, sheet), the map, then the attribution. It does not change
with the layout. The theme button follows the language select in the masthead, so the Tab order
of T-021 gains one stop there and is otherwise unchanged.

## Reasons for the main choices

- **A tint for actions, ember only for fire.** The run button is jade, not ember: ember is the
  colour of the thing being simulated, and a general accent would compete with the viridis overlay.
- **The map is the product, so it gets the whole window.** The panel floats over it, as in Apple
  Maps, instead of taking a column from it. The cost is a framing rule for the landscape.
- **The system font instead of a web font.** It follows the device, needs no download, and removes
  the font swap that was the only layout shift on load. The wordmark is set in the same family.
- **Radix scales instead of hand-picked hex values.** Each step has a documented job and both
  themes are matched by the authors, so a new component picks a step by its role.
- **Dark map tiles are dimmed, not inverted** (see Themes).
- **No monospace run id, no all-caps labels, no middle-dot strings.** These are template habits,
  and they add nothing here.

## Screenshots

`docs/demo/screenshots/design-v3/` has the four states (empty, running, result, error) and the
command menu at 1280 × 800 and 360 × 780, light and dark. The images of version 1 are in
`docs/demo/screenshots/redesign/`. Retake them with:

```
SHOTS_PREFIX=v3 SHOTS_DIR=design-v3 npx playwright test -c playwright.screens.config.ts capture
```

The capture spec (`e2e/screens/capture.screens.ts`) reuses the end-to-end mock API but loads real
map tiles. It is not part of CI. Images were reduced to 256 colours to keep them small.

## Pages and the home page (T-058)

The site has two pages. **`/` is the home page** and **`/map` is the map app**. A small router
(`src/router.tsx`, no dependency) reads the path; an unknown path is the not-found page (T-095). A
page loads on demand (`src/Root.tsx`), so the home page never loads Leaflet, map tiles or the GeoTIFF
decoder, and the map never loads the home page. The home page's text is its own locale file
(`home.json`), loaded with the page. A web server must answer `/map` with `index.html`: Vite's
server does, and Caddy needs `try_files {path} /index.html` (T-014).

The home page answers four questions in order: what is this (a headline, one sentence, one button
and the disclaimer, with a real result next to them), how does it work (three steps, which are a
real sequence), why a graphics card, and how far to trust it. Then four links. It reuses the tokens
and the components of the map (the language select, the theme button, the legend bar). The only new
tokens are two larger spaces and one larger title size.

- **The figure is a real run of the live model** (0.4-calibrated, WIL-199): the Kresna tile, 500
  members, wind 6 m/s toward 225°, 3 hours, ignition on grass at row 148, column 346, CPU engine,
  coloured with the same ramp as the app. `scripts/docs/bake_home_demo.py` makes the relief
  (`public/terrain/kresna-demo/`) and the still (`src/assets/home-result.png`, 7 KiB). The ember dot
  is the ignition point, which is what ember is for.
- **Every number has a source with the same value.** The numbers live in `src/home/content.ts`;
  `src/test/home.test.tsx` checks them against `docs/report/report.md`, and the figure's against its
  `meta.json`.
- **Records of earlier models say so.** The speed, the CPU and GPU comparison and the planned runs
  of the 2017 fire were measured with model 0.2. The runs fitted afterwards and the relief on `/kresna`
  are of model 0.3. Both models are from before the calibration. Each page that quotes them names the
  model. The two give the same results (`docs/model/spread-model.md`, parameter history).
- **It says what the model got wrong.** The comparison with the 2017 fire is stated as the report
  states it: a poor match, not a validation. The failed second test, of model 0.4 (`validation.md`,
  Part 4), stands beside it, and `/kresna` says it in the lede and in a section heading. The run with
  the 2019 fuel map is never quoted, because that map was made after the fire.
- **The product name is the locale key `app.title`,** and the page has no other literal of it, so a
  new name (M-22) is a one-line change.

Screenshots: `docs/demo/screenshots/home-v1/`, English and Bulgarian, light and dark, 1280 and 360 px.

## Redesign v2: interaction and performance

Version 2 added the interaction layer and a performance
budget. The aim is that the app moves smoothly, is fast and never surprises the user.

### Interaction

- **Command menu** (Ctrl+K, or ⌘K on Apple devices). It has commands for landscape, wind, run,
  clear and language. The filter field keeps focus: arrow keys move the highlight, Enter runs the
  command, Esc or the browser's Back closes the menu. A map button opens it too, for touch screens.
- **Shortcut hints** show in the menu rows, on the run button (Ctrl+Enter) and on the undo button
  (Ctrl+Z). They are also in `aria-keyshortcuts`. Phones hide them.
- **Undo toast.** Clearing a result, changing the landscape under a result, or starting a new run
  over one keeps the old result for 8 s. Undo brings it back without running again. The toast
  waits while it is hovered or focused.
- **Skeletons** take the place of the landscape list while it loads and of the result panel while
  a run is in progress. They have the shape of what is coming, so nothing moves when it arrives.
- **Stale-while-revalidate:** the landscape list from the last visit (up to 7 days old) is shown at
  once, and the API response replaces it.
- **Phone sheet.** A swipe down on the handle hides the sheet and enlarges the map. A map button
  (keyboard operable, `aria-expanded`) brings it back. When the user brings it back, the browser's
  Back gesture (Android predictive back included) hides it again.
- **Motion tokens:** `--dur-micro` 120 ms, `--dur-short` 220 ms, `--dur-long` 360 ms, with
  ease-out for enters. Only transform, opacity and one grid row animate. Every animation is a CSS
  transition, so a change reversed mid-way animates back from where it is.
- **View transitions** cross-fade panel states: clear, undo and landscape change. Without
  support, or under reduced motion, the change is instant. Reduced motion also stops the shimmer
  and the progress bar, and shortens all transitions to nothing.
- **Details:**
  - Tabular numerals everywhere.
  - Balanced headings (`text-wrap: balance`).
  - Squircle corners where `corner-shape` is supported, with the plain radius as the fallback.
  - 6 px of extra hit area on small touch controls, on top of the 44 px minimum.
  - Safe-area insets (`viewport-fit=cover`).
  - A colour placeholder behind the map tiles.
- **The map's keyboard help** now appears only for keyboard focus (`:focus-visible`), not after a
  tap on a map button. It is always in the accessibility tree, as before.

**DOM and Tab order.** The new buttons come after the map, so the T-021 Tab order of the sheet
and the map is unchanged. The menu is rendered only while it is open.

### Performance budget

| Measure                                   | Budget    | How it is checked                         |
| ----------------------------------------- | --------- | ----------------------------------------- |
| First-screen JavaScript, each page (gzip) | ≤ 131 KiB | `npm run check:budget` (deployment build) |
| Lighthouse mobile performance, demo page  | ≥ 90      | Lighthouse 13, mobile preset, median of 5 |
| Cumulative layout shift on load           | 0         | Lighthouse                                |
| Frame rate of any animation (laptop)      | ≥ 50 fps  | rAF frame timing during each animation    |

The limit was 120 KiB until 2 December 2026 (T-065). The cluster page adds a third route to the entry
script, which every page loads: the map went from 119.8 to 120.2 KiB, with nothing from the cluster page
itself (its code, text and sample data load on demand). The limit moved to 122 KiB so that the next
small change does not need another decision; the aim of the budget is unchanged. The maintainer
approved a second rise on the same day, 2 December 2026, to 125 KiB (T-035): the wind compass is
rendered on the first screen, so its chunk is now counted, and with it and the run history the map
measures 124.5 KiB (home 72.7, cluster 72.5).

On 3 December 2026 (T-067) the manager raised the limit from 125 to 126 KiB, and the maintainer will
be told. The check now builds and measures the deployment build itself (`VITE_API_BASE_URL=/`, as
`deploy/Dockerfile.web` does), because that is what visitors get; the 125 limit had been measured on
the default build (no API address, demo mode), which is about 0.5 KiB smaller. Measured on the
deployment build, the map was already 125.039 KiB on main before T-067 (124.510 on the default
build); with T-067 it is 125.253 (124.754).

On 5 December 2026 (T-088) the limit was raised from 126 to 131 KiB for the relief on the map page:
Kresna, the landscape the live API lists first, now opens as a relief, so the relief's own chunk
(the switch, the 2017 ignition button, the cell projection and the texture composer) is on the
map's first screen, and it measures 130.971 KiB on the deployment build. three.js (about 125 KiB)
stays out of every first screen.

**How the budget is met:**

- **The GeoTIFF decoder loads only when a result needs it.** It is prefetched when the ignition
  is chosen, so the result does not wait for it.
- **The map is created without a view.** The first tiles it loads are those of the landscape, so a
  phone does not load the overview of Bulgaria first and then throw it away.
- **The tile servers are preconnected.**
- **`index.html` pre-renders a static shell:** the same grid, with skeletons and no
  language-specific text. The first paint is the layout.
- **The masthead's brand block has a fixed height** (the wordmark plus two tagline lines). The
  system font differs per platform and wraps the tagline differently, so the map below it must not
  move. Since version 3 there is no web font to swap in.

**Measured on 13 November 2026 (version 3, production build).** First-screen JavaScript 117.2 KiB
gzip. Lighthouse 13 mobile performance 90 in each of five runs (median 90), cumulative layout shift 0,
total blocking time about 30 ms, largest contentful paint about 3.6 s on the throttled profile. The
score has little headroom: a change that adds first-screen JavaScript should be checked against it.
Layout shift was also measured with the mocked API at 1280 and 360 px in both themes: 0.

**Measured on 13 November 2026, with the home page (T-058).** First-screen JavaScript: map 118.1 KiB
gzip, home page 71.4 KiB. Lighthouse 13 mobile, three runs each: home page 100, 100, 100 (layout shift 0,
largest contentful paint about 1.7 s); map 94, 94, 99 (layout shift 0). The map's score is higher than
before the split because the map no longer shares its first screen with a page that does not need it.

### Time control (T-053)

The result shows a run in time: a play button and a slider in the `--action` tint, the moment as
text, two readouts and a growth chart. The chart line is `--ink-2` and its marker `--action`: it is
a readout, not data on the map, so it does not use the viridis ramp. Ember stays for the ignition
point. Playback changes only the alpha channel of the overlay canvas, never layout, and nothing
plays by itself, so reduced motion needs no extra rule. The control is loaded on demand, so the
first-screen budget holds (119.8 KiB). Its tab stops are the play button, then the slider, before the
opacity slider (T-021 order updated).

### Wind compass, arrow and current wind (T-035)

The compass is a 112 px dial on `--field` with a `--field-border` edge and a needle in `--action`;
ticks and letters are `--ink-3` and `--ink-2`. The eight presets reuse the former simulation-length
options (a 44 px target, `--action` when chosen), four to a row, so they fit 360 px. The button is
the quiet button, full width. The map arrow is `--ink` with a `--marker-ring` halo so it reads on
any tile, and it is not ember: it is not a fire. It starts 18 px from the ignition point, outside
the marker, and takes no pointer events. Everything is loaded on demand, in its own text file
(`wind.json`). The compass is on the first screen, so `npm run check:budget` now counts its chunk (`FIRST_SCREEN_LAZY`); the wind work adds about 3.5 KiB gzip to the map's first screen (`WindControls` 3.1, the arrow in the map chunk about 0.4). Tab order in the wind step: speed,
direction, the compass, the first preset (one stop for the group), the Open-Meteo link, then the
hours and minutes of the simulated time (the button joins when there is an ignition point).

### Simulated time (ADR-0029, WIL-154)

The three length options (T-048) are replaced by two number fields, hours and minutes, in the
two-column grid of the wind fields, under a legend "Simulated time". Below them a field note gives
the steps on the chosen landscape, from its `time_step_s`, and says when a run needs a graphics
card. A result shows the time next to each step with "≈", and a `.notice` under it names the basis
and links the calibration report. A run outside the calibrated domain gets `.time-caution`: a
`--fill` note with a `--rule` edge and `--ink` text, above the time control. It is neither red nor
ember, because the run did not fail and is not fire.

### Reading pages: guide, how it works, method (T-067)

Three pages share the home page's frame (`.home`, `.home-header`, `.home-main`, `.home-section`)
and add a row of page links (the current one on `--fill-hover`, `aria-current="page"`), a skip link
that appears on focus, and a way on (previous, next, open the map). The guide's steps are a real
sequence, so they are numbered like the home page's. Drawings are small inline SVGs coloured with
the tokens, so both themes work; they are decorative and the text carries everything they show.
Ember marks only the ignition point (and the progress bar of a run). Viridis appears only where it
shows a probability (the legend, the probability drawing and the toy ensemble). The fuel classes use
jade steps 6, 9 and 11 for grass, shrub and forest and sage for cropland and what does not burn.
The toy ensemble on "How it works" is computed in the browser by a tiny version of the step rule
and says so; none of its numbers are the model's. Tables use tabular numerals and right-aligned
numbers. On a phone everything stacks to one column and fits 360 px; every link is at least 44 px
high. Everything (frame, pages, text, styles) loads on demand: the entry grew by 0.18 KiB gzip
(the three route names and three command labels in both languages) and the map's first screen by
0.2 KiB (deployment build 125.039 to 125.253 KiB; default build 124.510 to 124.754), within the
budget of 126 KiB. Screenshots: `docs/demo/screenshots/learn-v1/`.

### Ways around the site (T-095)

- **An unknown path is the not-found page,** not the home page: the home page's frame, a title, one
  sentence, "Go to the home page" (`.button-primary`) and "Open the map". It is a lazy chunk with
  its own text file (`notFound.json`). The server still answers it with HTTP 200, as it answers
  every path with `index.html`.
- **The map and the cluster page link to the other pages** in a quiet row (`.page-links`): above the credits in the map footer, under the header on `/cluster`. It uses
  `--action-text`, `--text-xs` and 44 px targets, and the command menu's labels; the map's
  first screen grew by 0.28 KiB (deployment build 125.251 to 125.535 KiB).
- **Every tab title is "WildfireBG: page",** the map's included ("WildfireBG: Map").
- **The favicon is the brand mark** on a sage-12 tile with a sage-1 outline and an orange-9 ember
  (`public/favicon.svg`), one version for both themes; the innermost ring is left out so it reads at
  16 px.
- **The command menu gives focus back** to the control that opened it when it closes without
  running a command that moves focus.

### The relief (T-088)

- **One bold moment: the Kresna tile in relief.** The home page's figure and the new page
  `/kresna` ("The Kresna fire", the fourth reading page) show the tile as a lit diorama
  (three.js), with the main run's burn probability draped over it. On the home page the run replays
  once on arrival, by its mean arrival time, and then waits for the play button or the time slider
  (`formatMoment`, so the time scale still has one home). The relief turns and the ignition pulses
  only while the replay plays, so Pause stops every motion; under reduced motion nothing replays,
  turns or pulses. `/kresna` never moves on its own. Its observed 2017 burned area is a dashed
  `--ink` line over the prediction, with switches for both layers. A vertical swipe on the relief
  scrolls the page and a pinch zooms it (`touch-action: pan-y pinch-zoom`).
- **The data is static, not the API's.** The API serves no elevation (contract v1), so
  `scripts/docs/bake_web_terrain.py` bakes the deck's engine data into `public/terrain/kresna/`
  (182 KiB): 256 × 256 cells of 60 m, the 16-bit values packed as two 8-bit channels because a
  canvas reads PNGs at 8 bits. That is the 0.3 run of `/kresna`; the home page's 0.4 run is in
  `public/terrain/kresna-demo/` (130 KiB, `scripts/docs/bake_home_demo.py`), and `Terrain` picks one by
  its `land` prop. `kresna-demo` is not a landscape of the map.
- **Colours.** Ember is the ignition marker; viridis is the probability; `--ink` draws the wind arrow
  and the scar; the diorama's sides are `--rule` and the clear colour is `--paper`, read from the
  tokens at run time and again on a theme change. The fuel tint under the hillshade is a data colour,
  like viridis, and never appears in the chrome.
- **Loading.** The still of the same run (`home-result.png`) is the first paint. The terrain loads
  after it (`requestIdleCallback`), and three.js is imported only when WebGL is there and the device
  is not weak (`canUse3d`), as its own chunk (about 125 KiB gzip) outside every first screen. Without
  it the same texture is drawn flat, so both views say the same thing. The wheel scrolls the page,
  never the relief; dragging turns it. If the data cannot load the still stays, and `/kresna`, which
  has no still, says so in a sentence. The fetches are in `src/api/terrain.ts`.
- **On the map page.** For a landscape with a baked relief (`RELIEF_LANDSCAPES` in
  `src/three/cells.ts`, today only Kresna) the stage shows the relief instead of the flat map, in the
  part of the stage the floating panel leaves free. A click on the relief chooses the ignition point;
  the run's result, in the overlay's colours and opacity, is draped over it and follows the time
  control. The wind arrow follows the wind fields. Here the wheel zooms, because the stage is not a
  reading page. A switch beside the command button (`Map` / `3D relief`, `aria-pressed`) goes back to
  the flat map, which stays the way to choose a point by keyboard and the view without WebGL (the
  switch is then not shown). The ignition step offers the assumed 2017 ignition point as a button.
  A point and a cell of the relief are converted through the bake's UTM grid (`src/three/cells.ts`),
  as the API converts an ignition, not through the map's rectangle in degrees, which is up to about
  400 m wider at the corners.
