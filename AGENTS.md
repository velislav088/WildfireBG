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

- Codex: `api/`, `web/`, and the `scripts/` checks used by CI.
- Claude Code: `sim/`, `config/`, and the model specification in `docs/model/`.
- Shared, coordinated through the checkpoint: `docs/`, `agents/`, `.github/`.
