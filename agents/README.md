# Agents: how AI coding agents work in this repository

Two agents build this project: **Claude Code** and **OpenAI Codex**. The maintainer
(`velislav088`) decides scope, merges, and approves contract changes.

## Operating model

1. Work is split into **tasks**. Tasks, order, owners, blockers and due dates live in Linear
   (team WIL, project "WildfireBG: tournament build"); see `shared/linear-workflow.md`. Each task
   has one owner agent, a scope, and acceptance criteria, with a brief in `agents/tasks/active/`.
2. An agent starts a session by reading, in this order: the latest checkpoint, this
   file, `agents/shared/`, its role and workflow, and its task brief.
3. The agent works on a branch, opens a PR, and ends the session with a checkpoint.
4. The other agent (or the maintainer) reviews. The maintainer merges.

Nothing is handed over through chat. If it is not in the repository, it does not exist for
the next session.

## Folder map

| Path | Purpose |
|------|---------|
| `shared/project-context.md` | What the project is, its scope and non-goals |
| `shared/conventions.md` | Code, commit, branch and documentation rules |
| `shared/definition-of-done.md` | When a task counts as finished |
| `shared/linear-workflow.md` | How to pick, track and close work in Linear |
| `shared/glossary.md` | Fire and project terms, used consistently |
| `shared/do-not-touch.md` | Locked decisions and paths |
| `claude/role.md`, `claude/workflow.md` | Claude Code: what it owns and how it works |
| `codex/role.md`, `codex/workflow.md` | Codex: what it owns and how it works |
| `tasks/TEMPLATE.md` | Format for a task brief |
| `tasks/active/` | Open tasks |
| `tasks/done/` | Closed tasks, kept for the record |

## Ownership at a glance

`web/` moved from Codex to Claude Code on 9 November 2026.

| Area | Owner | Reviewer |
|------|-------|----------|
| `sim/`, `config/`, `docs/model/` | Claude Code | Codex |
| `web/` app: UI, design, translations, unit tests, Playwright flows | Claude Code | Codex |
| `api/`, CI (`.github/workflows/`, `scripts/` checks), `deploy/`, e2e infrastructure (`web/playwright.config.ts`, `web/e2e/mockApi.ts`) | Codex | Claude Code |
| `docs/` (general), `agents/`, `.github/` | Either, via PR | Maintainer |
| `docs/engine-interface.md`, `docs/api.md`, `docs/decisions/` | Proposed by owner | Maintainer approves |

## Rules that apply to every agent

- Read `CLAUDE.md` or `AGENTS.md` at the repository root first.
- Stay inside your task's scope. If a change is needed outside it, write it in the
  checkpoint as a proposal, or open a separate task. Do not expand scope silently.
- Ask the maintainer when a brief is ambiguous. Do not invent requirements.
- Never commit secrets, data files, or AI attribution (see `shared/conventions.md`).
