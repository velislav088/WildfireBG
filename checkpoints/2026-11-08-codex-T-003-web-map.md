# Checkpoint: 2026-11-08, codex, T-003 web map

- **Agent:** codex
- **Session length:** map implementation and browser QA
- **Sprint:** 0
- **Branch(es):** `feat/T-003-web-map-skeleton`
- **PR(s):** this branch's PR; T-002 merged as #19, issue #2 closed

## Done this session

- Implemented React 18/Vite/TypeScript map skeleton, Leaflet selection marker,
  wind inputs, HTTP and in-memory mock adapters, cancellable polling/backoff,
  translated status/errors, a preview rectangle and attribution footer.
- Moved T-002's brief to done after #19 merged; checked all criteria against its
  acceptance-evidence checkpoint and green API/repository/engine CI results.
- Independent web review found no important polling or map lifecycle issue.
  Fixed the i18n expression-literal guard with an observed red-to-green regression.

## Decisions made or changed

- None. Mock mode is explicit when VITE_API_BASE_URL is unset. No run/result is
  persisted. Only English is populated. Source map labels retain their language.
- Follow the maintainer's prototype order: T-007 next, then T-006. All engine
  gates are now open: T-001 (#18), T-002 (#19), T-004 (#20) have merged.

## Contracts touched

- `docs/engine-interface.md`: none.
- `docs/api.md`: none.
- `config/spread_model.yaml`: none.

## Tests and checks

- npm run lint, npm run typecheck, npm test -- --run, npm run build: pass;
  11 Vitest tests, production JS 354.15 KB / 109.38 KB gzip.
- npm run dev starts at 127.0.0.1:5173; lockfile generated. CI runs npm ci.
- Isolated Chromium QA: desktop 1280x900 and mobile 360x900. Actual map click,
  wind 8 m/s toward 90 degrees, submitted run_mock_1, succeeded, preview rectangle
  visible. Mobile scrollWidth=360, innerWidth=360, map width=360. No page errors.
- Base tiles loaded from OpenStreetMap; desktop and mobile screenshots inspected.
- Local screenshots: C:/Users/Gigabyte/Projects/WildfireBG/api/.venv/browser-qa/
  t003-desktop.png and t003-mobile.png. Not committed as generated test artifacts.
- Shared computer/browser access host unavailable; isolated browser QA used instead.
- CI web result remains a merge gate; do not merge unless green.

### Acceptance evidence

| Brief criterion | Test or check |
| --- | --- |
| Install/start, Bulgaria 42.7/25.5 zoom 7 | lockfile, npm run dev/browser QA; MapView map options; npm ci in CI |
| Map click marker and Intl coordinates | real browser click and screenshot; App test selects coordinates |
| Wind ranges and units | App test rejects speed 31/direction 361 and accepts valid values; screenshots show units |
| Contract POST and run id/state | HTTP API payload test; App flow test; real mock-mode browser run |
| Poll/backoff/terminal/unmount | polling tests assert [0,500,1500,3500] timing, terminal stop and AbortController cleanup |
| Translated error codes and fallback | App tests for engine_error and unknown_future_code |
| No hardcoded visible component text | AST test over App.tsx/MapView.tsx plus rejecting raw/expression/attribute fixture |
| 360px no horizontal overflow | Chromium DOM measurements 360=360 and inspected full-page screenshot |
| Attribution | App footer test and exact docs/data/ATTRIBUTION.md text in English keys |
| All module checks and CI | four local commands pass; verify web CI before merge |

## Blockers and open questions

- No T-003 blocker. Real results require T-006; current square is a preview only.

## Proposals outside scope

- None.

## Next three actions

1. [codex] T-007: after T-003 CI and merge, move brief to done and reread queue;
   decode the tiny fixture into a real probability overlay.
2. [codex] T-006: gates now met; implement and test the real subprocess adapter
   after the fixture overlay. Report immediately when real CPU output works in map.
3. [codex] T-009: after T-007, reread queue; brief is currently pending. Stop and
   request the brief after T-006 rather than inventing the end-to-end test scope.

## Notes for the next session

- Main has advanced concurrently with Claude Code; fetch before integration.
- Web worktree: C:/Users/Gigabyte/Projects/WildfireBG-web. API venv and ignored
  browser QA artifacts remain in C:/Users/Gigabyte/Projects/WildfireBG/api/.venv.
- Real CPU binary is being built under the ignored API venv, using the merged
  sim source without modifying sim. It is preparation for T-006, not its completion.
