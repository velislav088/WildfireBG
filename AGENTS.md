# AGENTS.md

Entry point for OpenAI Codex. Claude Code reads `CLAUDE.md`, which points here as well.
The full context lives in `agents/`.

## Read these, in order, before you start

1. The latest file in `checkpoints/`: where the project stopped and what is next.
2. `agents/README.md`: how agents work in this repository.
3. `agents/shared/project-context.md`, `agents/shared/conventions.md`,
   `agents/shared/definition-of-done.md`, `agents/shared/do-not-touch.md`.
4. Your role file: `agents/codex/role.md`, and workflow: `agents/codex/workflow.md`.
5. `agents/shared/linear-workflow.md`, then your next issue in Linear (team WIL, project
   "WildfireBG: tournament build", your agent label, state Todo, not blocked).
6. The brief for that issue in `agents/tasks/active/`.

## Hard rules

- Never push to `main`. Work on a branch named `<type>/<task-id>-<slug>` and open a PR.
  Merge only under the rule in `agents/README.md` ("Merging until 4 December"): green
  checks and a review from the other agent, or green checks alone for a documentation-only
  pull request.
- Write only the Linear id of the issue your PR completes in the PR. Never the id of another
  open issue or of a maintainer issue (`agents/shared/linear-workflow.md`).
- Commit messages follow Conventional Commits, in English.
- Do not add `Co-Authored-By` trailers or AI attribution to commits or PR text.
  Commits and PRs are authored under the maintainer's account only.
- Every source file keeps the header `SPDX-License-Identifier: GPL-3.0-or-later`.
- Do not change a contract (`docs/engine-interface.md`, `docs/api.md`,
  `config/spread_model.yaml` schema) without an ADR and the maintainer's approval.
- Never commit secrets or large data. Use environment variables and `.env.example`.
- Stop and ask when a task brief is ambiguous. Do not guess.
- End every session by writing a checkpoint (see `checkpoints/TEMPLATE.md`).

## Owned areas

- Codex: `api/`, CI (`.github/workflows/` and the `scripts/` checks it runs), deployment (`deploy/`,
  `scripts/dev/`, `scripts/smoke.py`, `docs/runbook.md`), and the end-to-end test infrastructure
  (`web/playwright.config.ts`, `web/e2e/mockApi.ts`, the CI job).
- Claude Code: `sim/`, `config/`, `scripts/data/`, the model specification in `docs/model/`, the web
  app in `web/` (UI, design, translations, unit tests and the Playwright flows that follow UI
  changes), and the competition deliverables (`docs/report/`, `docs/brochure/`, `docs/presentation/`).
  Changed on 9 November 2026: `web/` moved from Codex to Claude Code.
- From 12 November 2026, at the maintainer's request, Claude Code does T-045, T-046 and T-052 in
  `api/` as a lane takeover, and Codex reviews them. Codex's own order starts with T-014
  (`agents/README.md`, "Assignment from 12 November").
- Shared files and the rule for each: `agents/README.md`, "Shared files".

## Before you start an issue

- Work in a fresh worktree from the latest `origin/main` (`agents/shared/conventions.md`).
- Check what the issue is waiting for: another issue, the design system, the tunnel, a GPU machine
  (`agents/shared/linear-workflow.md`, "Things an issue may be waiting for").
- Deployment and worker design is decided: `docs/deploy-handoff.md`, ADR-0018, ADR-0019, and
  ADR-0022 (the host is the homelab behind a tunnel, not a VM).
