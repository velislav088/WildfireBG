# Checkpoint: 2026-11-09, codex, T-012 Bulgarian locale

- **Agent:** codex
- **Session length:** one session
- **Sprint:** 2
- **Branch(es):** `feat/T-012-bulgarian-locale`
- **PR(s):** [#59](https://github.com/velislav088/WildfireBG/pull/59), open against main

## Done this session

- Restored the takeover context from main at 1c9ccc7. No existing T-012 branch or PR.
  Created `C:/Users/Gigabyte/Projects/WildfireBG-t012`; left other worktrees untouched.
- WIL-37 set to In Progress, then In Review when #59 opened. Created its missing brief
  from the exact Linear requirements.
- Added all 58 Bulgarian leaf keys, including the 10 stable API errors, known landscape
  names, warnings, legend, map labels and attribution. Proper names and licence identifiers
  retain their source spelling.
- Added an accessible language selector with guarded localStorage reads/writes. A saved
  supported choice wins over browser preferences; bg-BG resolves to bg; fallback is en.
- Leaflet translations update without rebuilding the map, preserving the result,
  marker, zoom, wind and opacity.
- Added recursive locale validation to web CI, both-language browser flows and mobile
  screenshots uploaded as the `playwright-mobile-locales` CI artifact.
- Updated web README and recorded the implementation plan. Independent code review found
  no blocking findings; added its suggested explicit zoom-preservation assertion.

## Decisions made or changed

- None. Existing i18next architecture and ADR-0005 preserved.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- Baseline original 29 Vitest tests passed; three new language tests initially failed
  against the English-only implementation. Final Vitest: 33 passed.
- `npm run lint`, `npm run typecheck`, Prettier on changed source files, and
  `git diff --check`: passed.
- `npm run check:locales`: 58 matching non-empty keys. Temporarily removed
  `bg.controls.run`: exit 1, `Missing in bg: controls.run`. Whitespace-only value:
  exit 1, `Empty or non-string translation: controls.run`. Extra bg key:
  exit 1, `Missing in en: controls.extra`. Original file restored in finally.
- `npm run test:e2e`: 8 passed, including both-language success, error and 360 px
  layouts, storage-denied submission/switching, saved choice on reload, zoomed result
  preservation. The Playwright command also builds the production app successfully.
- Visually inspected both full-page 360 px screenshots; all text fits without horizontal
  overflow. Screenshots remain under ignored `web/test-results/`.
- English audit: existing TypeScript AST checks passed for every production JSX
  component (App, MapView, OverlayControls). Source search for visible JSX/accessible
  literals found none. API/map string search found only the mock landscape name
  (translated by its ID), developer diagnostics and stable error codes. API-provided
  names for future unknown landscapes and third-party base-tile labels remain data.
- Initial sandbox esbuild read denial resolved by running checks with approved escalation.
- Remote implementation CI: [42581540991](https://github.com/velislav088/WildfireBG/actions/runs/42581540991)
  passed repository, engine, API, web and Playwright jobs on 4e8f6fe. GPU job skipped
  by the existing workflow condition. Mobile screenshots are available in the run's artifact.

## Blockers and open questions

- No implementation blockers. Maintainer language review requested for
  “Невалидирана учебна оценка” (unvalidated educational estimate) and
  “Плътност на слоя” (overlay opacity).

## Proposals outside scope

- None.

## Next three actions

1. [maintainer] WIL-37 T-012: review PR #59, including the two Bulgarian wording notes.
2. [maintainer] WIL-37 T-012: merge after review and green checks.
3. [codex] WIL-37 T-012: after merge and green main CI, mark Done and archive its brief;
   WIL-47 T-021 can then use the localized UI for its accessibility/mobile pass.

## Notes for the next session

- Windows PowerShell blocks npm.ps1; use `npm.cmd` and `npx.cmd`.
- Chromium revision is installed locally. No API, engine, GPU or database is needed
  for the HTTP-mocked browser suite.
- During test strengthening, a style snapshot taken mid-zoom failed; the test now waits
  for the final image width before comparing the result across language changes.
