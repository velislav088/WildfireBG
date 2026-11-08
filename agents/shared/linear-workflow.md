# Linear workflow

Linear is the source of truth for **what to do and when**: team WIL, project
"WildfireBG: tournament build". The repository is the source of truth for **how and why**
(ADRs, contracts, briefs, checkpoints). GitHub Projects is not used.

Linear is connected through MCP in Claude Code and Codex. The project documents "Working
agreement" and "Schedule" in Linear hold the full rules and dates.

## Picking the next task

1. List issues in the project with your agent label (`Claude` or `Codex`) and state Todo.
2. Take the highest priority, then the earliest due date.
3. Skip issues that are blocked (a blocker is not Done). Say so in your checkpoint and take the
   next one that is not blocked. If none is open, stop and tell the maintainer.
4. Never take an issue with another label. Issues labelled `Maintainer` are for the human, and
   issues labelled `Decision` block the work that depends on them until answered.
5. If the issue has no brief in `agents/tasks/active/`, write one from the issue (template:
   `agents/tasks/TEMPLATE.md`) and put the Linear id in it. Do not change the acceptance criteria.

## While working

- Set the issue to **In Progress** when you start, **In Review** when the PR is open, and
  **Done** only after the PR is merged and CI on `main` is green.
- Branch name: `<type>/<T-id>-<slug>`. Put the Linear id (for example `WIL-26`) in the PR body so
  the GitHub integration links the PR.
- Out-of-scope findings become new Linear issues in Backlog, plus a line in the checkpoint.
  Do not enlarge an existing issue.
- Add a short comment on each issue you touched: what changed, the PR link, what is next.
- Long agent-only detail goes in a collapsible `+++ Agent notes ... +++` section of the description.
- Do not move maintainer issues, change due dates or milestones, or cancel issues without asking.

## Checkpoints

The "Next three actions" list names Linear ids (for example `[claude] WIL-26 T-008`).
