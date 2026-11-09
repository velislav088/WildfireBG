# WildfireBG web design

Design record for the map app (T-041, Linear WIL-74). Tokens and rules live in
[`src/styles.css`](src/styles.css); this file says what they are and why.

## Idea: a cartographer's field sheet

WildfireBG is a map you read, so the interface borrows from printed topographic maps. The map is
the canvas and gets all the space it can. The controls sit in a quiet margin, like the legend sheet
beside a map. The one bold element is fire itself. Ember is used only for the ignition point and a
run in progress, so a viewer's eye goes to where the fire starts and to whether it is still burning.

The burn-probability colours (viridis, `src/map/colorRamp.ts`) are the data. They are never used in
the interface chrome, so nothing in the controls can be mistaken for part of the result.

## Tokens

Colour, as CSS variables on `:root`. Dark mode follows `prefers-color-scheme`. Its values are
chosen separately for the dark surface; they are not an automatic inversion.

| Token                    | Light                 | Dark                  | Role                                                    |
| ------------------------ | --------------------- | --------------------- | ------------------------------------------------------- |
| `--paper`                | `#f2f4f1`             | `#0d1613`             | Page and map background, a cool lichen grey (not cream) |
| `--sheet`                | `#fbfcfa`             | `#13201c`             | Side panel and bottom sheet                             |
| `--ink`                  | `#13261f`             | `#e3ebe6`             | Text, spruce black                                      |
| `--ink-2` / `--ink-3`    | `#46564e` / `#56655d` | `#b0beb6` / `#9eb0a6` | Secondary and small text                                |
| `--rule`                 | `#cfd8d1`             | `#2c3d36`             | Hairlines between steps and rows                        |
| `--field-border`         | `#7f9187`             | `#6f857b`             | Input borders, step markers                             |
| `--action`               | `#1e4d3e`             | `#8fd0b2`             | Run button, completed steps, slider                     |
| `--ember`                | `#c53a12`             | `#ff7a45`             | Ignition point, current step, progress only             |
| `--error` / `--error-bg` | `#9e2416` / `#fbe9e5` | `#ffb4a8` / `#3a1a15` | Error message                                           |
| `--focus`                | `#1f5fad`             | `#8ab4f8`             | Keyboard focus ring                                     |

Contrast, measured with the WCAG formula:

- Text tokens are at least 5.4:1 on their backgrounds in both themes (AA needs 4.5:1).
- Ember, focus and field borders are at least 3.2:1 (non-text AA needs 3:1).
- The Playwright suite runs axe on the light theme (`accessibility.e2e.ts`) and on the dark theme
  (`design.e2e.ts`) in both languages, with no violations.

**Type.** IBM Plex Sans as one variable font (`@fontsource-variable/ibm-plex-sans`, self-hosted, SIL
OFL). It has full Cyrillic for Bulgarian, and its width axis replaces a second family:

- Titles, step numbers and the wordmark use `font-stretch: 82%`, the condensed sans of map
  labelling.
- Body text is at normal width.
- Figures use tabular numerals, so coordinates and values do not jitter.
- Scale: 12, 13.5, 15 (body), 18, 22, 27 px.

**Spacing** 4, 8, 12, 16, 24, 32 px. **Radius** 4 px on fields, 8 px on the run button and map
controls, 18 px on the phone sheet: larger radius for larger, more movable surfaces. **Targets**: every
control is at least 44 × 44 px (T-021).

## Layout

```
Desktop (> 760 px)                          Phone (≤ 760 px)
┌──────────────┬──────────────────────┐     ┌───────────────────┐
│ masthead     │                      │     │ masthead + lang   │
├──────────────┤                      │     ├───────────────────┤
│ sheet        │        map           │     │       map         │
│  1 Landscape │   (fills the rest)   │     │     (52 dvh)      │
│  2 Ignition  │                      │     ╭───────────────────╮
│  3 Wind      │                      │     │ ── sheet          │
│  Run         │                      │     │  1 2 3, Run,      │
│  status      │                      │     │  status, result   │
│  result      │                      │     ├───────────────────┤
├──────────────┴──────────────────────┤     │ attribution       │
│ attribution (full width)            │     └───────────────────┘
└─────────────────────────────────────┘
```

**Desktop**

- A 384 px sheet beside the map. The page never scrolls; only the sheet does.
- When a result or an error appears, the sheet scrolls it into view. Focus does not move.

**Phone**

- The map comes first, and the sheet overlaps its lower edge with a grabber and rounded top. It
  reads as a bottom sheet and scrolls with the page.
- No horizontal scroll at 360 px.

**DOM order** is masthead (language), sheet (landscape, wind, run, result controls), map, then
attribution. It does not change with the layout, so the Tab order T-021 tests stays as it was.

**The numbered steps** are a real sequence: choose the landscape, then the ignition, then the wind.
Each marker shows its state:

- outlined: to do
- ember ring: the next step to complete
- filled spruce: done

**The progress bar** is indeterminate, because the API reports states (queued, running), not a
percentage. It stops under `prefers-reduced-motion`.

## Reasons for the main choices

- **Spruce for actions, ember only for fire.** An ember run button was the first idea. It was
  dropped because it made ember a general accent that competed with the viridis overlay and read as
  a stock warm-clay accent.
- **Dark map tiles are dimmed, not inverted.** Inverted OpenStreetMap tiles turn forests purple and
  water orange, which would clash with the overlay. The filter applies to the tile pane only, so the
  overlay keeps its colours.
- **Keyboard help appears on the map when the map has focus.** It is always in the accessibility
  tree (`aria-describedby`) and becomes visible when the map or its controls get focus, which is
  when a keyboard user needs it.
- **No monospace run id, no all-caps labels, no middle-dot strings.** These are template habits, and
  they add nothing here.

## Screenshots

`docs/demo/screenshots/redesign/` has before and after images at 1280 × 800 and 360 × 780, light and
dark, in four states (empty, running, result, error). It also has two live runs against the real
stack (synthetic-01 light, Kresna dark). Retake them with:

```
SHOTS_PREFIX=after npx playwright test -c playwright.screens.config.ts
```

The capture spec (`e2e/screens/capture.screens.ts`) reuses the end-to-end mock API but loads real
map tiles. It is not part of CI. Images were reduced to 256 colours to keep them small, so the ember
dot can look darker than it is on screen.

## Redesign v2: interaction and performance

The field-sheet design stays as it is. Version 2 adds the interaction layer and a performance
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

| Measure                                  | Budget    | How it is checked                         |
| ---------------------------------------- | --------- | ----------------------------------------- |
| First-screen JavaScript (entry, gzip)    | ≤ 120 KiB | `npm run build && npm run check:budget`   |
| Lighthouse mobile performance, demo page | ≥ 90      | Lighthouse 13, mobile preset, median of 5 |
| Cumulative layout shift on load          | 0         | Lighthouse                                |
| Frame rate of any animation (laptop)     | ≥ 50 fps  | rAF frame timing during each animation    |

**How the budget is met:**

- **The GeoTIFF decoder loads only when a result needs it.** It is prefetched when the ignition
  is chosen, so the result does not wait for it.
- **The map is created without a view.** The first tiles it loads are those of the landscape, so a
  phone does not load the overview of Bulgaria first and then throw it away.
- **The tile servers are preconnected.**
- **`index.html` pre-renders a static shell:** the same grid, with skeletons and no
  language-specific text. The first paint is the layout.
- **The masthead's brand block has a fixed height** (the wordmark plus two tagline lines). The
  web font's swap therefore cannot move the map below it. That swap was the only layout shift on
  load.
