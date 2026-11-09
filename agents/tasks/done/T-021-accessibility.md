# T-021: Accessibility and mobile pass on the map app

- **Status:** Done — PR #63 merged; main CI 42584073483 passed
- **Owner:** agent:codex
- **Sprint:** 2
- **Depends on:** T-012 (merged)
- **Linear issue:** WIL-47
- **Related ADRs:** ADR-0005
- **Branch:** `feat/T-021-accessibility`

## Goal

The app is usable by keyboard, on a phone and with a screen reader, and the overlay colours are readable by people with colour blindness.

## Scope

**In scope**

- `web/`: map keyboard interaction, accessible labels and announcements, focus styling, mobile targets, overlay legend and automated accessibility checks.
- Task, implementation plan and checkpoint documentation.

**Out of scope**

- API and engine behaviour, model parameters, contracts, unrelated dependency upgrades.

## Acceptance criteria

- [x] Every control is reachable and operable by keyboard, with visible focus.
- [x] Controls have labels in both languages. Status changes are announced (`aria-live`).
- [x] Overlay palette is colour-blind safe and the legend has numeric values.
- [x] No horizontal scroll at 360 px; touch targets are at least 44 px.
- [x] An automated accessibility check (axe) runs in the Playwright suite with no serious violations.
- [x] CI is green.

## How to test

From `web/`: `npm run lint`, `npm run typecheck`, `npm run check:locales`, `npm test -- --run`, `npm run build`, `npm run test:e2e`. All must pass. The HTTP-mocked suite uses the synthetic probability GeoTIFF and blank base tiles; no service or GPU is required. Inspect both 360 px screenshots saved under `web/test-results/`.

## Notes for the agent

Branch: `feat/T-021-accessibility`. Report anything you cannot fix as a short list in the PR. Retain real Leaflet arrow and zoom keyboard behaviour. Add axe to Playwright as explicitly requested. Do not modify `docs/api.md` or `docs/engine-interface.md`.

## Done when

Definition of done (`agents/shared/definition-of-done.md`) holds, plus all acceptance criteria above. Merge and Done transition remain with the maintainer/coordinating session.

