# CLAUDE.md

Entry point for Claude Code. Codex reads `AGENTS.md`, which uses the same rules.
The full context lives in `agents/`.

## Start every session here

1. Read the latest file in `checkpoints/`.
2. Read `agents/README.md`, then `agents/shared/*`.
3. Read `agents/claude/role.md` and `agents/claude/workflow.md`.
4. Read `agents/shared/linear-workflow.md`, then take your next issue in Linear (team WIL,
   project "WildfireBG: tournament build", your agent label, state Todo, not blocked).
5. Read its brief in `agents/tasks/active/`. Work only inside its scope.

## Hard rules

- Never push to `main`. One branch and one PR per task: `<type>/<task-id>-<slug>`.
- Conventional Commits in English. Subject lines are 72 characters or fewer.
- No `Co-Authored-By` trailers and no AI attribution in commits or PR text.
  Everything is authored under the maintainer's account.
- Keep the SPDX header `SPDX-License-Identifier: GPL-3.0-or-later` on every new source file.
- Contracts are changed only through an ADR and the maintainer's approval:
  `docs/engine-interface.md`, `docs/api.md`, and the schema of `config/spread_model.yaml`.
- No secrets and no large data files in git.
- If the brief is ambiguous, ask. Do not invent requirements.
- End each session with a checkpoint in `checkpoints/`.

## Your ownership

`sim/` (C++17 engine, CPU reference first, CUDA second), `config/`, `docs/model/`, and the web
app in `web/` (since 9 November 2026). Codex owns `api/`, CI, deployment and the end-to-end test
infrastructure (`web/playwright.config.ts`, `web/e2e/mockApi.ts`, the CI job).
