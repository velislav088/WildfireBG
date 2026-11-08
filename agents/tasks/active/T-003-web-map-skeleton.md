# T-003: Web map skeleton with i18n

- **Status:** In review (local checks and browser QA passed; CI pending)
- **Owner:** agent:codex
- **Sprint:** 0
- **Depends on:** T-002 for the live API; this task uses mocked API responses first
- **GitHub issue:** see Project board, T-003
- **Related ADRs:** ADR-0003, ADR-0005
- **Branch:** `feat/T-003-web-map-skeleton`

## Goal

A React, Vite and TypeScript app with a Leaflet map centred on Bulgaria. A user clicks a point,
sets wind speed and direction, submits a run, sees its status, and sees a result placeholder.
Every visible string comes from react-i18next, with English as the only populated locale.

## Scope

**In scope**

- `web/` only: Vite project, TypeScript strict mode, ESLint, Prettier, Vitest, Testing Library,
  react-i18next, Leaflet, an API client in `web/src/api/`, the map and controls components,
  and the attribution footer text from `docs/data/ATTRIBUTION.md`.
- A mock API layer (MSW or a simple adapter) used when `VITE_API_BASE_URL` is unset.
- `web/README.md` with run instructions.

**Out of scope**

- Rendering a real `burn_probability.tif`. Sprint 1 adds the overlay (T-007). For this task,
  show a placeholder overlay (a static coloured square) to prove the layer wiring.
- Bulgarian translations. Only the English locale. A CI check for missing keys comes in Sprint 1.
- Playwright end-to-end tests (Sprint 1).
- Any change to `docs/api.md`.

## Acceptance criteria

- [ ] `npm ci && npm run dev` starts the app. The map loads centred on Bulgaria (42.7 N, 25.5 E, zoom 7).
- [ ] Clicking the map sets an ignition marker and shows its latitude and longitude, formatted with `Intl`.
- [ ] Wind speed (0–30 m/s) and direction (0–360°) controls validate their ranges and show the value with units.
- [ ] "Run simulation" calls `POST /v1/runs` through `web/src/api/` with the contract's body shape, and shows the returned run id and state.
- [ ] The app polls `GET /v1/runs/{id}` until a terminal state, with a backoff, and stops on unmount.
- [ ] Error codes from the API map to i18n keys (`errors.<code>`). Unknown codes show a generic message.
- [ ] No visible string is hard-coded in components. A lint rule or test asserts this for the main components.
- [ ] Layout works at 360 px wide with no horizontal page scroll.
- [ ] Attribution footer present, text from `docs/data/ATTRIBUTION.md`.
- [ ] `npm run lint`, `npm run typecheck`, `npm test -- --run`, and `npm run build` pass; CI `web` job is green.

## How to test

```
cd web
npm ci
npm run lint
npm run typecheck
npm test -- --run
npm run dev
```

## Notes for the agent

- Keep the design plain and legible. Accessibility matters: labels on controls, keyboard
  reachable map controls, sufficient contrast. Use `frontend-design` guidance only if it does not slow the MVP.
- Put the Leaflet map in a single component. Keep map state out of the API layer.
- Store only the active locale in state. Do not store results or runs in localStorage.
- Use English strings in `web/src/i18n/locales/en/`, namespaced by component.
