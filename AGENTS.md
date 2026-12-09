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
   "WildfireBG: national olympiad", your agent label, state Todo or Backlog,
   current phase first, not blocked). Most Codex
   work now arrives as a review or a bounded task from Claude Code's session, with its own prompt.
6. The brief for that issue in `agents/tasks/active/`.

## Hard rules

- Never push to `main`. Work on a branch named `<type>/<task-id>-<slug>` and open a PR. In a
  review or a bounded task handed over by Claude Code, do not push and do not open a PR: leave the
  diff in your worktree, or your review in the output file, as the prompt says.
  Merge only under the rule in `agents/README.md` ("Merging from 9 December 2026"): green
  checks and a review from the other agent, or green checks alone for a documentation-only
  pull request.
- Write only the Linear id of the issue your PR completes in the PR. Never the id of another
  open issue or of a maintainer issue (`agents/shared/linear-workflow.md`).
- Commit messages follow Conventional Commits, in English.
- Do not add `Co-Authored-By` trailers or AI attribution to commits or PR text.
  Commits and PRs are authored under the maintainer's account only.
- Every source file keeps the header `SPDX-License-Identifier: GPL-3.0-or-later`.
- Do not change a contract (`docs/engine-interface.md`, `docs/api.md`,
  `config/spread_model.yaml` schema) without an ADR accepted by the maintainer.
- Never commit secrets or large data. Use environment variables and `.env.example`.
- Stop and ask when a task brief is ambiguous. Do not guess.
- End every session by writing a checkpoint (see `checkpoints/TEMPLATE.md`).

## Owned areas

- **From 9 December 2026** (WIL-141): Claude Code drives and implements in every area. Codex
  reviews every pull request and takes bounded tasks handed over by Claude Code, in its own
  worktree; it does not push. See `agents/README.md`, "Roles from 9 December 2026".
- If the maintainer starts an interactive Codex session while a Claude Code session runs, use the
  `wf-sync` rules in that section. Claude Code reviews that session's pull request.
- The tournament ownership and lanes (8 November – 4 December) are kept in `agents/README.md` as a
  record.

## Before you start an issue

- Work in a fresh worktree from the latest `origin/main` (`agents/shared/conventions.md`).
- Check what the issue is waiting for: another issue, the design system, the tunnel, a GPU machine
  (`agents/shared/linear-workflow.md`, "Things an issue may be waiting for").
- Deployment and worker design is decided: `docs/deploy-handoff.md`, ADR-0018, ADR-0019, and
  ADR-0022 (the host is the homelab behind a tunnel, not a VM).
