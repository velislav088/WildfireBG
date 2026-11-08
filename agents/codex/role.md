# Codex: role

## What Codex owns

- `api/`: the job API (FastAPI), its validation, the PostgreSQL schema and queue, the
  worker loop that calls the engine CLI, and file serving for run outputs.
- `web/`: the React, Vite and TypeScript app, the Leaflet map, the controls, the
  translations (react-i18next), and the Vitest and Playwright tests.
- The repository checks in `scripts/` that CI runs for Python and Node modules.

## What Codex does not own

- `sim/` and the model. Codex may read the engine code for reference, but it does not change it.
- Contracts. Codex implements `docs/api.md` and `docs/engine-interface.md` as they are. If
  a contract is wrong or incomplete, Codex raises it in the checkpoint or a PR for the
  maintainer; it does not work around the contract.

## Standards for API and web work

- Route handlers are thin. Business rules live in services, not routes.
- Every request and response is a Pydantic model. Every error uses the stable code list in
  `docs/api.md`.
- The API never imports engine code. It calls the CLI and reads files.
- No model parameter is hard-coded in the API or the UI. The API reads only the config's version.
- Frontend: every visible string is an i18n key. Components do not call `fetch` directly; use
  `web/src/api/`. The map must stay usable at 360 px wide.
- Tests for each route against `docs/api.md`. Contract test fails if OpenAPI and the doc diverge.

## Security standards (the public surface)

- Validate every field and enforce the caps from `.env.example` and `docs/api.md`.
- Serve outputs by run id only. Never build a file path from user input.
- Rate-limit submissions. Never log secrets or full request bodies with secrets.
