# Checkpoint: 2026-11-09, codex, T-021 accessibility

- **Agent:** codex
- **Session length:** one coordinated session
- **Sprint:** 2
- **Branch(es):** `feat/T-021-accessibility`
- **PR(s):** [#63](https://github.com/velislav088/WildfireBG/pull/63), open for WIL-47

## Done this session

- Created an isolated worktree from `origin/main` at dec1393 after T-012 merged.
- Set WIL-47 In Progress, then In Review after PR #63 opened; created its missing brief with the exact Linear acceptance criteria.
- Added Enter/Space ignition selection at the map centre, a visible focus crosshair and translated visible keyboard instructions linked with `aria-describedby`. Leaflet arrow pan and zoom controls remain functional; child control events do not select ignition.
- Kept the polite, atomic run live region mounted before state changes, including submission. Existing ignition live announcements and alert errors remain translated.
- Retained the sequential Viridis palette and transparent zero; added 0/25/50/75/100% numeric ticks and a translated slider value.
- Added 44 px native controls/Leaflet zoom targets and focus outlines with a white halo over map tiles.
- Added `@axe-core/playwright` and both-language initial/result/error scans with zero violations required, plus keyboard simulation and mobile geometry checks. Existing CI automatically discovers these tests.
- Updated web README and implementation plan. No API, engine, contract or model changes.

## Decisions made or changed

- None. Existing Viridis colour stops are retained; numeric lightness progression and quarter ticks supplement hue.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- New browser regressions initially failed: no accessible map instructions and Enter did not select ignition. Increasing targets exposed Leaflet CSS specificity; the final override is verified by measured dimensions.
- `npm run lint`, `npm run typecheck`, `npm run check:locales`: passed; 59 matching non-empty keys.
- `npm test -- --run`: 33 passed. `npm run build`: passed.
- `npm run test:e2e -- --workers=2`: 12 passed. Six full-page axe scans across initial, successful result and translated error states in English/Bulgarian returned zero violations, with no rule exclusions.
- Keyboard flow tabs through native fields, uses their arrow keys, pans Leaflet, chooses ignition with Enter and Space, activates zoom buttons, submits and adjusts opacity. Both locales check all input/select/button/link bounds >=44 px and zero horizontal overflow at 360 px.
- Inspected both 360 px full-page screenshots in `web/test-results/`: instructions, controls, legend ticks, focus, overlay and footer fit. Screenshots use `mobile.png`, included in existing CI `playwright-mobile-locales` artifact pattern.
- Prettier on changed source/test files and `git diff --check`: passed.
- Compared `npm audit` with a pristine baseline package/lock snapshot: both have the same 10 advisories (8 moderate, 2 critical), same affected package names. Adding axe introduces no advisory. Major dependency upgrades remain outside WIL-47.

## Blockers and open questions

- No implementation blocker. Automated accessibility and keyboard checks passed; no manual screen-reader user assessment was performed. Axe cannot establish complete assistive-technology compatibility.
- CI run [42583205626](https://github.com/velislav088/WildfireBG/actions/runs/42583205626) is running. Root code review found no blocking findings.

## Proposals outside scope

- Existing dependency advisories are unchanged; coordinated dependency work remains separate.

## Next three actions

1. [codex] WIL-47 T-021: record final remote CI evidence on PR #63.
2. [maintainer] WIL-47 T-021: review the PR and both mobile screenshots; merge after green checks.
3. [codex] WIL-47 T-021: after merge and green main CI, mark Done and archive the brief.

## Notes for the next session

- Worktree: `C:/Users/Gigabyte/Projects/WildfireBG-t021`; `npm.cmd`/`npx.cmd` avoid PowerShell script policy.
- Browser suite uses port 4173 with HTTP mock responses and blank OpenStreetMap tiles. No real API/GPU/database is needed.
- `role=application` is retained for the existing Leaflet keyboard interaction; map instructions explain navigation and Tab exits normally.

