# Checkpoint: 2026-11-13, claude, T-057 design system

- **Agent:** claude (web path)
- **Session length:** one session
- **Sprint:** 1
- **Branch(es):** `feat/T-057-design-system`
- **PR(s):** the pull request that carries this file. Reviewer: Codex (the change touches
  `.github/workflows/ci.yml` and `web/e2e/`, which Codex owns). Not merged.

## Done this session

Started with the `frontend-design` skill, as the brief says.

- **Colour system:** Radix Colors 3.0.0 (MIT). Five scales (sage, jade, orange, red, blue) copied
  from the published package as sRGB values into `web/src/tokens.css`, with `light-dark()` holding
  both themes in one declaration. The values were read from the package, not typed from memory.
  Semantic tokens map to Apple's roles: label, secondary and tertiary label, separator, fill, tint,
  material. Contrast of every text pair is measured and listed in `web/DESIGN.md`.
- **Design language:** Apple's Human Interface Guidelines. The map fills the window and one
  translucent panel floats over it (blur, saturation, 20 px corners); the phone keeps its bottom
  sheet, solid. The system font replaces IBM Plex Sans (full Cyrillic on every platform, nothing to
  download); the `@fontsource-variable/ibm-plex-sans` dependency is removed.
- **Token rule:** `npm run check:tokens` fails if `styles.css` holds a raw colour, font size, space
  or radius. It was shown to fail on a deliberately bad rule, and CI runs it.
- **Theme choice:** a button in the masthead steps through System, Light and Dark
  (`web/src/ui/theme.ts`, `ThemeButton.tsx`). "System" sets nothing; a forced choice is applied by a
  small script in `index.html` before the first paint. Five unit tests cover it, including blocked
  storage and Bulgarian.
- **Landscape framing:** `fitBounds` now leaves room for the floating panel (`framing()` in
  `MapView.tsx`), so a landscape is not centred behind it.
- **Docs:** `web/DESIGN.md` is version 3 (system, tokens, contrast table, themes, layout, reasons,
  measured budget); the interaction and performance sections of version 2 are kept. `web/README.md`
  names the new check and theme.
- **Screenshots:** 20 images in `docs/demo/screenshots/design-v3/`: four states and the command menu,
  at 1280 × 800 and 360 × 780, light and dark. Reduced to 256 colours (1.3 MB in all).

## Decisions made or changed

- **Text variants of two tokens.** Radix step 11 of jade and orange measured 4.4 and 4.3 against the
  panel, below 4.5 for small text. `--action-text` and `--ember-text` are mixes toward step 12 and
  measure 5.5 or better. The fills stay on step 11 (4.6 with white text on the run button).
- **Wordmark at 22 px, not 28 px.** The language select and the theme button need the width of the
  masthead. 28 px (`--text-2xl`) is kept for the home page (T-058).
- **Tagline clamp is three lines on a wide screen.** In Bulgarian it did not fit in two.
- **Ember stays out of the tint.** The run button is jade; ember is the ignition point, the current
  step and the progress bar only.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- `npm run lint`, `typecheck`, `check:locales` (103 keys in both), `check:tokens`: clean.
- Vitest: 59 passed (54 before; five new for the theme).
- Playwright: 36 passed, including axe in light and dark, English and Bulgarian, at 1280 and
  360 px. Two e2e files changed, both named for Codex:
  - `accessibility.e2e.ts`: the Tab order has one new stop, the theme button after the language
    select. Reason: the button is in the masthead.
  - `design.e2e.ts`: the desktop layout test expected the map beside the sheet; the map now fills the
    window and the panel floats over it, so the test checks that.
- `npm run build` and `check:budget`: first-screen JavaScript 117.2 KiB gzip (budget 120).
- Lighthouse 13, mobile, five runs against the production build: performance 90 each time (median
  90), cumulative layout shift 0, total blocking time about 30 ms. The score has no headroom.
  Layout shift was also 0 against the mocked API at both sizes in both themes.
- Bulgarian at 360 and 1280 px, dark: no horizontal overflow, no cut-off text except the tagline
  clamp described above.
- **Not done:** a run on the real local stack in the browser (the brief asks for one). Every run in
  this session was against the Playwright mock API with real Leaflet and real map tiles. The change
  is visual and touches no request, so the risk is low, but it is not the same check.

## Review round 1 (Codex, on d8789f2): three findings, all fixed

1. **The educational note was off screen on a phone.** `.map-notice` kept the desktop left offset
   (x = 420 at 360 px wide). The phone rule now resets it. Test: after a result, with the sheet open and
   collapsed, the note lies fully in the viewport.
2. **The keyboard ignition used a different centre than the framing.** Framing centred a landscape in the
   free part of the map, but Enter chose the centre of the whole map, and at 780 px the crosshair was
   behind the panel. There is now one centre of the free part: `freeLeft()` in `MapView.tsx` feeds
   `framing()` and `unobscuredCentre()` (Enter or Space), and the crosshair uses
   `calc(50% + var(--panel-edge) / 2)`. Tests at 780, 900 and 1280 px: the crosshair is right of the panel,
   and the chosen point lies inside the landscape with no warning.
3. **The token check let raw values through.** It accepted `color: red`, `padding: 2vh`,
   `border-radius: 50%` and a raw colour in a custom property. It now rejects named colours, every length
   unit including `%` and `vh`, colours and lengths inside `var()` fallbacks, and custom properties with raw
   values. Its tests (`scripts/check-tokens.test.mjs`, 33 cases) cover each. The stricter check found
   five real offences in `styles.css`, now tokens: `--radius-round` (four circles) and `--menu-offset`.

Both layout tests were shown to fail without the CSS fix and pass with it.
Unit tests: 92 (59 before). Playwright: 40 (36 before). First-screen JavaScript 117.3 KiB.

## Blockers and open questions

- None blocking. The maintainer may want to look at the screenshots (comment on the Linear issue).
  The work does not wait for him.
- A forgotten `vite preview` on port 4173 made a Playwright run fail with the wrong build, because
  Playwright reuses a server on its port. Stop any preview server before running the suite.

## Proposals outside scope

- The command menu still repeats its group name in every row and has no icons; T-059 reorganises it
  on the new tokens.
- If a Content-Security-Policy is added in T-014, the inline theme script in `index.html` needs its
  hash in `script-src`. Noted in `DESIGN.md`.

## Next three actions

1. [claude, web] [WIL-98 T-058] Home page. It builds on this branch until the pull request is merged.
2. [claude, api] [WIL-84 T-046] Queue rules for remote workers, on top of T-045.
3. [codex] Review this pull request and #127.

## Notes for the next session

- Use only tokens from `web/src/tokens.css`. Add a token there, with its role in `DESIGN.md`, rather
  than a literal in `styles.css`.
- The product name is the locale key `app.title`; keep it in one place (M-22).
- The worktree is `Projects\WildfireBG-t057`. Remove it after the merge.
