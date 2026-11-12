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
4. The other agent (or the maintainer) reviews. Until 4 December an agent may merge under the
   rule below ("Merging until 4 December"). Outside that rule, only the maintainer merges.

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
| `sim/`, `config/`, `docs/model/`, `scripts/data/` | Claude Code | Codex |
| `web/` app: UI, design, translations, unit tests, Playwright flows | Claude Code | Codex |
| `docs/report/` (English and Bulgarian), `docs/brochure/`, `docs/presentation/`, `scripts/docs/` | Claude Code | Maintainer |
| `api/`, CI (`.github/workflows/`, `scripts/` checks, `scripts/ci/`), `deploy/`, `scripts/dev/`, `scripts/smoke.py`, e2e infrastructure (`web/playwright.config.ts`, `web/e2e/mockApi.ts`) | Codex | Claude Code |
| `docs/runbook.md`, `docs/deploy-handoff.md` | Codex | Claude Code |
| `docs/` (general), `agents/`, `.github/` (other than workflows) | Either, via PR | Maintainer |
| `docs/engine-interface.md`, `docs/api.md`, `docs/decisions/` | Proposed by owner | Maintainer approves |

## Assignment from 12 November 2026

On 12 November the maintainer asked for more of the remaining work to go to Claude Code, and for
both agents to work at the same time. The lanes above stay as they are for review and for
everything not listed here. Until the submission on 4 December:

| Work | Does it | Reviews it |
|------|---------|------------|
| T-045, T-046, T-052 (`api/`, the queue and the arrival-time route) | Claude Code (lane takeover) | Codex |
| T-014, T-023, T-024, T-047, T-056 (`deploy/`, workers, the runner) | Codex | Claude Code |
| T-055, T-038, T-016 | Codex | Claude Code |
| T-057, T-058, T-053, T-059 (`web/`: the design system, the home page, watching the fire grow, the command menu), then the optional T-037 | Claude Code | Codex |
| T-060 (the approximate time scale: an ADR and the model documents) | Claude Code | The maintainer |
| T-026, T-015, T-022, the optional web issues | Claude Code | Codex or the maintainer |

- The Linear label says who does the task. `Claude` on an `api` issue is this takeover, not a
  mistake. Each such pull request says "lane takeover" and names Codex as the reviewer.
- The two paths run in parallel. T-014 is written now and merged after T-046, so that the
  deployment files are tested against the real queue.
- Claude Code keeps Codex's conventions and tests in `api/`; Codex reviews at the start of its
  next session, before its own task.
- Claude Code has two paths that share no file: the `api/` path (T-046, T-060, T-052) and the
  `web/` path (T-057, T-058, T-053, T-059, in that order, then the optional T-037). They may run as two sessions in two
  worktrees. A session takes the next issue of its own path only.
- Every `web/` task from T-057 on starts by invoking the `frontend-design` skill and uses only
  the tokens of `web/DESIGN.md`. The maintainer asked for both on 12 November.
- The project's name and its domain are not decided (M-22). Write no domain name into the
  repository, and keep the product name in one place in `web/`.
- The public site runs on the homelab, not on a VM (ADR-0022). Agents work there as the
  maintainer's user without `sudo`, and leave the other containers on that machine alone.

## Merging until 4 December

Decided by the maintainer on 12 November 2026, for the time until the submission on 4 December.
An agent may merge a pull request when **all** of these hold:

1. Every check is green on the latest commit.
2. The other agent has reviewed it on the pull request, and every finding is fixed or answered.
   An agent never counts its own review.
3. It does not change a contract (`docs/engine-interface.md`, `docs/api.md`, the schema of
   `config/spread_model.yaml`) beyond the exact text of an accepted ADR. Anything more waits
   for the maintainer.
4. If it changes `sim/`, `config/` or `scripts/data/`, the laptop GPU runner is online first.

**Documentation-only pull requests need green checks only.** That means: no file under `sim/`,
`api/`, `web/`, `deploy/`, `scripts/`, `config/` or `.github/` changes. Plans, briefs,
checkpoints, the report sources and the presentation files are in this group. The Bulgarian
texts are still approved by the maintainer before the submission (M-10).

How to merge: squash, so the pull request title becomes the commit. Then, in the same session,
restore the Linear states the merge changed (`shared/linear-workflow.md`), move the brief to
`tasks/done/` and remove the worktree. The agent that merges says so in a comment on the pull
request, with the name of the reviewer.

The maintainer may merge or stop anything at any time. The rule ends on 4 December; after that
only the maintainer merges, as before.

## Shared files: how two agents avoid colliding

Some files are edited by tasks from both lanes. The rule for each:

| File | Rule |
|------|------|
| `web/e2e/mockApi.ts` | Codex owns it. Claude Code may add a mocked route or field that a web task needs, and names the change in the PR for Codex's review. |
| `.github/workflows/ci.yml` | Codex owns it. A task from the other lane that needs a CI step (for example the report PDF build) adds that one step in its own PR and names it for Codex's review. |
| `docs/runbook.md` | Codex owns it. Claude Code edits only the engine and data sections its task names. |
| `.env.example`, `deploy/.env.example` | The task that adds a variable documents it. One variable, one line, a safe placeholder. |
| `docs/api.md`, `docs/engine-interface.md` | Changed only by the task whose ADR approves the change, with exactly the approved text. |
| `docs/plan.md`, `agents/` | Changed in planning sessions and by the maintainer. A task does not edit them; it proposes in its checkpoint. |
| `checkpoints/`, `agents/tasks/` | Every agent adds its own files. Nobody edits another agent's checkpoint. |

Two tasks that touch the same source files are never open at the same time: Linear orders them
with "Blocked by". If you find two unblocked issues that would edit the same file, take one,
and comment on the other.

## Rules that apply to every agent

- Read `CLAUDE.md` or `AGENTS.md` at the repository root first.
- Stay inside your task's scope. If a change is needed outside it, write it in the
  checkpoint as a proposal, or open a separate task. Do not expand scope silently.
- Ask the maintainer when a brief is ambiguous. Do not invent requirements.
- Never commit secrets, data files, or AI attribution (see `shared/conventions.md`).
