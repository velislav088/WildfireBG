# CLAUDE.md

Entry point for Claude Code. Codex reads `AGENTS.md`, which uses the same rules.
The full context lives in `agents/`.

## Start every session here

1. Read the latest file in `checkpoints/`.
2. Read `agents/README.md`, then `agents/shared/*`.
3. Read `agents/claude/role.md` and `agents/claude/workflow.md`.
4. Read `agents/shared/linear-workflow.md`, then take your next issue in Linear (team WIL,
   project "WildfireBG: tournament build", your agent label and the lane label of this session,
   state Todo, not blocked).
5. Read its brief in `agents/tasks/active/`. Work only inside its scope.

## Hard rules

- Never push to `main`. One branch and one PR per task: `<type>/<task-id>-<slug>`.
  Merge only under the rule in `agents/README.md` ("Merging until 4 December"): green
  checks and a review from the other agent, or green checks alone for a documentation-only
  pull request.
- Write only the Linear id of the issue your PR completes in the PR. Never the id of another
  open issue or of a maintainer issue (`agents/shared/linear-workflow.md`).
- Conventional Commits in English. Subject lines are 72 characters or fewer.
- No `Co-Authored-By` trailers and no AI attribution in commits or PR text.
  Everything is authored under the maintainer's account.
- Keep the SPDX header `SPDX-License-Identifier: GPL-3.0-or-later` on every new source file.
- Contracts are changed only through an accepted ADR: `docs/engine-interface.md`, `docs/api.md`,
  and the schema of `config/spread_model.yaml`. Until the freeze of 27 November the manager
  accepts the ADR under the maintainer's delegation of 16 November; after it, the maintainer.
- No secrets and no large data files in git.
- If the brief is ambiguous, ask. Do not invent requirements.
- End each session with a checkpoint in `checkpoints/`.

## Your ownership

`sim/` (C++17 engine, CPU reference first, CUDA second), `config/`, `scripts/data/`, `docs/model/`,
the web app in `web/` (since 9 November 2026), and the competition deliverables: `docs/report/`
(English source and the Bulgarian report), `docs/brochure/` and `docs/presentation/`. Codex owns
`api/`, CI, deployment (`deploy/`, `scripts/dev/`, `docs/runbook.md`) and the end-to-end test
infrastructure (`web/playwright.config.ts`, `web/e2e/mockApi.ts`, the CI job). Files both lanes
touch, and the rule for each, are in `agents/README.md` ("Shared files"). From 16 November 2026
your work is in three lanes: docs, map and pages (`agents/README.md`, "Lanes and assignment from
16 November"). The `api/` takeover of 12 November ends when T-046 and T-052 merge. Every `web/`
task starts by invoking the `frontend-design` skill and uses only the tokens of `web/DESIGN.md`.

## Before you start an issue

- Work in a fresh worktree from the latest `origin/main` (`agents/shared/conventions.md`).
- Check what the issue is waiting for: another issue, the design system, the tunnel, a GPU machine
  (`agents/shared/linear-workflow.md`, "Things an issue may be waiting for").
- A merge that changes `sim/`, `config/` or `scripts/data/` starts the GPU job on the
  maintainer's laptop. Check that the runner is online first (`docs/runbook.md`).
