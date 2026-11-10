# Claude Code: workflow

## Start of session

1. Read `CLAUDE.md`, then the latest file in `checkpoints/`.
2. Read `agents/shared/*`, `agents/claude/role.md`, and your open brief in `agents/tasks/active/`.
3. Confirm the brief's acceptance criteria and scope. If anything is unclear, ask before coding.
4. Create your branch `<type>/<task-id>-<slug>` in a fresh worktree from the latest `origin/main`
   (`agents/shared/conventions.md`). Check what the issue is waiting for
   (`agents/shared/linear-workflow.md`).

## During the session

- Work in small commits, each a valid Conventional Commit.
- Run the engine tests after each meaningful change: `cmake --build sim/build && ctest --test-dir sim/build`.
- Do not change contracts or `config/spread_model.yaml` schema without an ADR. Propose in the PR.
- Keep scope. Record any discovered out-of-scope work as a proposal in the checkpoint.

## End of session

1. Ensure tests pass locally and the branch is pushed.
2. Open or update the PR using `.github/PULL_REQUEST_TEMPLATE.md`. Name the task, the ADR
   if any, and how the work was tested.
3. Write a checkpoint in `checkpoints/YYYY-MM-DD-<agent>-<short>.md` using
   `checkpoints/TEMPLATE.md`. Include the three next actions and which agent should take them.
4. Update the task brief's status line.
5. Do not add AI attribution to the commit, PR, or checkpoint text beyond what the template asks.

## Handoff to Codex

When engine output is needed by the API or the web app, state in the checkpoint: the
contract version, the exact CLI invocation, and an example `run_manifest.json` path (a fixture
in `sim/tests/fixtures/`).
