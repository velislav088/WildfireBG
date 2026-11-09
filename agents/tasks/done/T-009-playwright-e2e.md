# T-009: Playwright end-to-end test (click to overlay)

- **Status:** Done (PR #56, main CI run 42553128827)
- **Owner:** agent:claude, on Codex's behalf under the maintainer's authorisation (Codex out of usage)
- **Sprint:** 1
- **Depends on:** T-003, T-007 (both Done)
- **Linear issue:** WIL-27
- **Related ADRs:** ADR-0005 (i18n UI)
- **Branch:** `feat/T-009-playwright-e2e`

Written from the Linear issue on 9 November 2026. The scope and acceptance criteria are copied
unchanged.

## Goal

An automated browser test that proves the main user flow works and keeps working: click on the
map, set wind, run, see the overlay.

## Scope

**In scope**

- Playwright tests in `web/`, run in CI against a mocked API, so no GPU, database or engine is
  needed.
- Flow 1 (success): click a point, set wind, run, see the status change to succeeded, see the
  overlay and legend.
- Flow 2 (error): the API returns `ignition_outside_landscape`; a translated error message appears
  and no overlay is drawn.
- Flow 3 (layout): at 360 px wide there is no horizontal page scroll and the controls are reachable.
- A documented manual smoke test against the real local stack (T-017). It is not part of CI.
- The CI job that runs the tests (`.github/workflows/ci.yml`).

**Out of scope**

- Any change to `api/`, `sim/` or the contracts.

## Acceptance criteria

- [x] The three flows pass in CI. Failures upload a screenshot and a trace as artifacts.
- [x] No fixed sleeps: tests wait on visible state.
- [x] The tests run in under 3 minutes in CI, and are not flaky over 10 consecutive local runs.
- [x] `npm run lint`, `npm run typecheck`, `npm test -- --run` and `npm run build` still pass. CI is
  green.
- [x] `web/README.md` explains how to run the tests locally and how to run the manual smoke test.

## How to test

```sh
cd web
npm ci
npx playwright install chromium        # once; CI uses --with-deps
npm run test:e2e
npx playwright test --repeat-each=10   # flakiness check
```

## Notes for the agent

- The in-app `MockApi` (T-003) always succeeds, so it cannot produce the Flow 2 error. The mock
  therefore sits at the HTTP boundary. The app is built with `VITE_API_BASE_URL` set to its own
  origin and uses the real `HttpApi` client. Playwright answers `/v1/*` with `page.route`,
  following `docs/api.md` and the `MockApi` lifecycle (queued, running, succeeded). The overlay
  bytes are the T-007 fixture `src/test/fixtures/burn_probability.tif`.
- Same origin avoids CORS preflights. OpenStreetMap tiles are stubbed, so CI does not depend on
  the tile server.
- Selectors use roles and labels (an accessibility check too). English strings come from the
  locale file, not copies.
- Test files are `e2e/*.e2e.ts`, so Vitest does not collect them.

## Done when

The definition of done holds, the PR names WIL-27, and main CI is green.
