# Codex: role

> **From 9 December 2026** (WIL-141) Claude Code drives and implements in every area, and Codex reviews every pull request and takes bounded tasks handed over by Claude Code. See `agents/README.md`, "Roles from 9 December 2026". The ownership below is the tournament's (8 November – 4 December), kept as a record and as the list of each agent's areas of experience.

## What Codex owns

- `api/`: the job API (FastAPI), its validation, the PostgreSQL schema and queue, the
  worker loop that calls the engine CLI, and file serving for run outputs.
- CI: `.github/workflows/` and the repository checks in `scripts/` that CI runs.
- Deployment: `deploy/`, `scripts/dev/`, `scripts/smoke.py`, `docs/runbook.md` and
  `docs/deploy-handoff.md`. The design is decided in ADR-0018 and ADR-0019; Codex builds it and
  does not create accounts, buy services or change repository settings.
- The end-to-end test infrastructure: `web/playwright.config.ts`, `web/e2e/mockApi.ts`, and the CI job
  that runs the browser tests.

## What Codex does not own

- `sim/` and the model. Codex may read the engine code for reference, but it does not change it.
- The web app in `web/` (since 9 November 2026: UI, design, translations, unit tests and the
  Playwright flows). Claude Code owns it. Codex may review it.
- Contracts. Codex implements `docs/api.md` and `docs/engine-interface.md` as they are. If
  a contract is wrong or incomplete, Codex raises it in the checkpoint or a PR for the
  maintainer; it does not work around the contract.

## Standards for API work

- Route handlers are thin. Business rules live in services, not routes.
- Every request and response is a Pydantic model. Every error uses the stable code list in
  `docs/api.md`.
- The API never imports engine code. It calls the CLI and reads files.
- No model parameter is hard-coded in the API or the UI. The API reads only the config's version.
- Tests for each route against `docs/api.md`. Contract test fails if OpenAPI and the doc diverge.

## Security standards (the public surface)

- Validate every field and enforce the caps from `.env.example` and `docs/api.md`.
- Serve outputs by run id only. Never build a file path from user input.
- Rate-limit submissions. Never log secrets or full request bodies with secrets.
