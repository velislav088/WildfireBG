# T-057: Design system for the web app, and the map app restyled on it

- **Status:** In Review (PR #131; QA changes required, 14 November 2026)
- **Owner:** agent:claude
- **Sprint:** 1
- **Depends on:** none. T-058, T-053, T-059 and the optional T-037 come after it, in that order (same files)
- **Linear issue:** WIL-97
- **Related ADRs:** ADR-0005
- **Branch:** `feat/T-057-design-system`

Written on 12 November 2026 from the maintainer's review of the demo (M-07). He asked for a real
design system and colour system, for more work on the interface, and for the `frontend-design`
skill to be used. He named Apple as the model to copy.

## Goal

The web app has one documented design system, and the map app is restyled on it. Every later web
task (the home page, the command menu, the run details, the animation) uses its tokens and adds
none of its own. A jury member who opens the site should see an interface that looks finished.

## The system (decided on 12 November under the maintainer's delegation)

- **Design language: Apple's Human Interface Guidelines, applied to the web.** The reference
  product is Apple Maps on the web: the map fills the window, controls float over it in
  translucent panels, and the phone uses a bottom sheet. Take from the guidelines the type
  hierarchy, the 8-point spacing grid, semantic colours (label, secondary label, separator,
  fill), materials, continuous corners and 44-point targets.
- **Colour system: Radix Colors.** Each scale has twelve steps with a fixed role: 1 and 2 are
  backgrounds, 3 to 5 are component backgrounds, 6 to 8 are borders, 9 and 10 are solid fills,
  11 and 12 are text. Light and dark values are matched. Copy only the scales in use into
  `styles.css` as CSS variables, with the licence note; add no runtime dependency.
- **What is not copied.** Apple's fonts are not licensed for the web: use the system font stack
  (which is San Francisco on Apple devices) or one self-hosted family with full Cyrillic. No
  Apple icon, logo or product screenshot is used.

## Scope

**In scope**

- `web/DESIGN.md`: version 3 of the design record.
- `web/src/styles.css`, the components in `web/src/`, `web/index.html` (the static shell).
- A theme choice: system, light or dark, kept in `localStorage` inside try/catch.
- `web/scripts/`: a check that no raw colour or size is used outside the token definitions.
- `docs/demo/screenshots/`: new screenshots.
- The Playwright and unit tests that the restyle touches.

**Out of scope**

- The home page (T-058) and the structure of the command menu (T-059). Restyle the menu's
  surface only.
- New features. Any change to `docs/api.md` or the API.
- `web/playwright.config.ts` and `web/e2e/mockApi.ts` beyond what `agents/README.md` ("Shared
  files") allows.

## Acceptance criteria

- [ ] `web/DESIGN.md` names the system and lists every token with its role: colour by role, type scale, spacing, radius, elevation and material, motion. It says what was kept from the field-sheet design and why.
- [ ] No colour, font size, spacing or radius literal is left in `styles.css` outside the token definitions. `npm run check:tokens` (new) fails on one, and CI runs it.
- [ ] Rules that stay: ember is used only for the ignition point and a run in progress; the viridis ramp is used only for data; every control is at least 44 by 44 px; reduced motion is respected.
- [ ] Text contrast is at least 4.5:1 and non-text contrast at least 3:1 in both themes. The axe checks pass in both themes and both languages.
- [ ] The typeface has full Cyrillic and is self-hosted or a system font. Bulgarian text is checked at every size of the scale; nothing is cut off or wraps badly in the panel at 360 px.
- [ ] The theme choice works without a reload, follows the system by default, and does not flash the wrong theme on load.
- [ ] The performance budget of `web/DESIGN.md` holds: first-screen JavaScript at most 120 KiB gzip, Lighthouse mobile performance at least 90, layout shift 0.
- [ ] The Tab order tested by T-021 is unchanged, or the test is updated and the pull request says why.
- [ ] Before and after screenshots at 1280 by 800 and 360 by 780, light and dark, in the four states (empty, running, result, error) are in the pull request and as a comment on the Linear issue.
- [ ] Unit and Playwright tests pass. CI is green.

## How to test

```
cd web
npm run lint && npm run typecheck && npm test -- --run
npm run check:tokens
npm run build && npm run check:budget
npx playwright test
SHOTS_PREFIX=v3 npx playwright test -c playwright.screens.config.ts
```

Then one real run in the browser on the local stack (`./scripts/dev/demo.ps1 start`), light and
dark, in English and Bulgarian, on a 360 px wide window.

## Notes for the agent

- **Start by invoking the `frontend-design` skill**, before reading the styles and before any
  code. The maintainer asked for this by name. Follow it for the direction and the details; the
  system above is the frame it works in.
- **Read `web/DESIGN.md` first.** Version 1 ("a cartographer's field sheet") and version 2
  (interaction and the performance budget) are on `main`. Keep what is proven: the ember rule,
  the data-only colour ramp, the numbered steps, the skeletons, the undo toast, the phone sheet
  behaviour, the motion tokens. The change is the visual system, not the interaction model.
- **Translucent panels over a map need care.** Text on a blurred map must still meet the contrast
  numbers: measure against the darkest and the lightest map area, or give the panel enough
  opacity. `backdrop-filter` costs frames on a phone; check the 50 fps budget.
- **Suggested scales:** a green-tinted grey for neutrals (`sage` or `olive`), a green for actions
  (`jade` or `grass`), `tomato` or `orange` for ember, `red` for errors, `blue` for focus. The
  choice is yours within the rules above; record it in `DESIGN.md`.
- **The name is not final** (M-22). Keep the wordmark as text from one locale key, not as an
  image or a drawn logo, so that a new name is a one-line change.
- **Do not wait for the maintainer.** Post the screenshots on the Linear issue and carry on. His
  comments, if any, become a follow-up issue.
- Codex reviews. Name the changes to the end-to-end tests in the pull request.

## Done when

Definition of done holds, the criteria above are met, and the checkpoint names T-058 as next.
