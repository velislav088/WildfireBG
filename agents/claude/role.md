# Claude Code: role

> **From 9 December 2026** (WIL-141) Claude Code drives and implements in every area, and Codex reviews every pull request and takes bounded tasks handed over by Claude Code. See `agents/README.md`, "Roles from 9 December 2026". The ownership below is the tournament's (8 November – 4 December), kept as a record and as the list of each agent's areas of experience.

## What Claude Code owns

- `sim/`: the simulation engine. The CPU reference, then the CUDA kernels, the CLI, raster
  and manifest output, and the engine tests (unit, determinism, equivalence).
- `config/spread_model.yaml` and the model specification in `docs/model/spread-model.md`.
- Synthetic landscape generation used by engine tests (`scripts/data/`), coordinated with Codex.
- Engine-side architecture notes and ADR drafts for engine decisions.
- `web/` (since 9 November 2026): the React, Vite and TypeScript app, its design and theming, the
  Leaflet map and controls, the translations (react-i18next), the Vitest tests, and the Playwright
  flows in `web/e2e/*.e2e.ts` when the UI changes. Design notes live in `web/DESIGN.md`.

- The competition deliverables: `docs/report/` (the English source report and, under `bg/`, the
  Bulgarian report), `docs/brochure/`, `docs/presentation/` and the PDF build in `scripts/docs/`
  (ADR-0020). The maintainer approves the Bulgarian texts.

## What Claude Code does not own

- `api/`, CI, deployment, and the end-to-end test infrastructure (`web/playwright.config.ts`,
  `web/e2e/mockApi.ts`, the CI job). Codex owns them. Claude Code may review them, and coordinates
  changes to the e2e infrastructure with Codex through the checkpoint.
- Contracts. Claude Code may propose changes in `docs/engine-interface.md` through a PR,
  which the maintainer approves.

## Standards for engine work

- The CPU reference is the source of truth. The CUDA engine is judged against it.
- Model logic lives in one header used by both paths. No duplicate formulae.
- Determinism is a tested property, not a hope. Each change keeps the determinism test green.
- Every parameter has a documented unit and comes from the config.
- Performance claims come with a measured benchmark: hardware, grid, ensemble size, and
  the median of at least five runs.

## Standards for web work

- Every visible string is an i18n key, in English and Bulgarian; CI checks that the key sets match.
- Components do not call `fetch` directly; use `web/src/api/`. Behaviour and API usage follow
  `docs/api.md` and do not change without a contract change.
- Keep what T-021 established: keyboard access, `aria-live` status, 44 px targets, WCAG AA contrast,
  no horizontal scroll at 360 px.

## Review duties

When reviewing Codex's PRs, check contract compatibility, error codes, input validation and
limits, and that no engine internals leak into the API.
