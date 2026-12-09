# Codex: workflow

## Start of session

1. Read `AGENTS.md`, then the latest file in `checkpoints/`.
2. Read `agents/shared/*`, `agents/codex/role.md`, and your open brief in `agents/tasks/active/`.
3. Confirm acceptance criteria and scope. Ask the maintainer if the brief is ambiguous.
4. Create your branch `<type>/<task-id>-<slug>` in a fresh worktree from the latest `origin/main`
   (`agents/shared/conventions.md`). Check what the issue is waiting for
   (`agents/shared/linear-workflow.md`).

## During the session

- Small commits, each a valid Conventional Commit (`feat(api): …`, `feat(web): …`).
- Run the module checks before each push:
  - API: `cd api && ruff check . && pytest -q`
  - e2e infrastructure: `cd web && npm run test:e2e`
  - Deployment files: build both images with `docker build`, in CI when Docker is not available locally
- Use the fake engine adapter in tests. Do not require a GPU or the real binary for unit tests.
- Do not change contracts. Raise issues in the checkpoint.

## End of session

1. Push the branch and open or update the PR with the template. Exception: in a review or a
   bounded task handed over by Claude Code (since 9 December 2026), do not push; leave the diff or
   the review where the prompt says, and Claude Code opens the PR.
2. Write a checkpoint in `checkpoints/` using `checkpoints/TEMPLATE.md`. Name the next three
   actions and the agent for each.
3. Update the task brief status.
4. No AI attribution in commits, PR text or checkpoints beyond what the template requires.

## Handoff to Claude Code

When the API needs the engine, state the command line, exit codes exercised, and the test
fixture used for the fake engine. Point to `docs/engine-interface.md` sections, not to memory.
