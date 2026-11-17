# Linear workflow

Linear is the source of truth for **what to do and when**: team WIL, project
"WildfireBG: tournament build". The repository is the source of truth for **how and why**
(ADRs, contracts, briefs, checkpoints). GitHub Projects is not used.

Linear is connected through MCP in Claude Code and Codex. The project documents "Working
agreement" and "Schedule" in Linear hold the full rules and dates. `docs/plan.md` ("Execution
plan") shows how the tasks depend on each other.

## Picking the next task

1. List issues in the project with your agent label (`Claude` or `Codex`), the lane label of
   your session (`agents/README.md`, "Lanes and assignment from 16 November") and state Todo.
   If the maintainer did not name a lane, ask which one before you take an issue.
2. Take the highest priority, then the earliest due date.
3. Skip issues that are blocked (a blocker is not Done). Say so in your checkpoint and take the
   next one that is not blocked. If none is open, stop and tell the maintainer.
4. Never take an issue with another label. Issues labelled `Maintainer` are for the human, and
   issues labelled `Decision` block the work that depends on them until answered.
5. If the issue has no brief in `agents/tasks/active/`, write one from the issue (template:
   `agents/tasks/TEMPLATE.md`) and put the Linear id in it. Do not change the acceptance criteria.
6. If the issue and its brief disagree, the Linear issue wins. Fix the brief in your PR and say
   so in the checkpoint.

## Things an issue may be waiting for

Check these before you start, not after you are stuck. If one is missing, comment on the issue
with what is missing, leave it in Todo, and take the next issue. The exception is a brief that
says which part can be done without it (T-014 without the tunnel, T-051 step 1 without the GPU):
do that part first.

| Waiting for | How to check |
|-------------|--------------|
| Another issue | The issue's "Blocked by" relations in Linear |
| The redesign PR #79 (all `web/` work) | Merged on 10 November 2026: T-041 (WIL-74) is Done and `web/DESIGN.md` is on `main`. Nothing waits for it now |
| The tunnel to the homelab (ADR-0022; there is no VM) | The issue of T-063 has a comment that says the tunnel is healthy. The Cloudflare account exists since 16 November; Claude Code creates the tunnel through the connector |
| The project's name and its domain | M-22 (WIL-101) is Done and its comment has both. Until then the site is on the tailnet only, and no domain name is written anywhere. The site is public only after M-23 (the nameservers) is Done too |
| The approximate time scale | The maintainer approved option B of ADR-0023 on 16 November. Moments are shown in steps and approximate minutes once T-060 is merged |
| The design system (every `web/` task after it) | T-057 (WIL-97) is Done and `web/DESIGN.md` on `main` is version 3 |
| The laptop GPU (RTX 5050) | `nvidia-smi` on the laptop shows the card. For a merge that changes an engine input, `gh api repos/velislav088/WildfireBG/actions/runners` must also show `wildfirebg-rtx5050` online: the runner does not start by itself when the laptop is plugged in |
| The homelab GPU (GTX 1660) | `tailscale ping homelab`, then `ssh velislav@homelab nvidia-smi` from the laptop. The M-19 check passed on 12 November 2026. The CUDA toolkit is in the home directory: `export PATH=$HOME/cuda-12.9/bin:$PATH` and `source ~/wf-venv/bin/activate` before a build |
| The approval of a contract change | The ADR is Accepted. Until the freeze of 27 November the manager accepts it under the maintainer's delegation of 16 November, and the ADR says so |

## While working

- Set the issue to **In Progress** when you start, **In Review** when the PR is open, and
  **Done** only after the PR is merged and CI on `main` is green.
- Branch name: `<type>/<T-id>-<slug>`.
- Out-of-scope findings become new Linear issues in Backlog, plus a line in the checkpoint.
  Do not enlarge an existing issue.
- Add a short comment on each issue you touched: what changed, the PR link, what is next.
- Long agent-only detail goes in a collapsible `+++ Agent notes ... +++` section of the description.
- Do not move maintainer issues, change due dates or milestones, or cancel issues without asking.

## Linear ids in pull requests

The GitHub integration attaches a PR to **every** Linear id it finds in the branch name, the PR
title, the PR body and the commit messages. It then moves each attached issue: to In Progress
when commits are pushed, to Done when the PR is merged. It does this even for issues the PR
only mentions, and it keeps the attachment after the id is removed from the text.

- Write **only the id of the issue the PR completes** in the PR body ("Linear issue: WIL-83").
- Never write the id of another open issue or of a maintainer (`M-`) issue in a PR title, PR
  body, branch name or commit message. Refer to other work by its task id (`T-014`, `M-04`) or
  by a file path. Task ids are not Linear ids and are safe.
- A PR that completes only part of an issue (for example the API half of a task that also has a
  web half) will still move the issue to Done on merge. After the merge, set the issue back to
  the state the work really reached.
- **After every push and every merge:** list the issues updated in the last hour
  (`updatedAt: -PT1H`) and restore any state the integration changed wrongly. Record what you
  restored in the checkpoint.

## Decisions

- Issues labelled `Decision` are answered by the maintainer, in a comment. Agents do not decide
  them and do not start work that depends on an open one.
- The maintainer may delegate a decision in a session ("do what you think is best"). The agent
  then records, in a comment on the decision issue: that it was delegated, the date, the
  decision and the ADR that holds it. Only then is the issue set to Done.
- A decision that changes a contract needs an accepted ADR. Until the freeze of 27 November the
  manager accepts it under the maintainer's delegation of 16 November; after it, the maintainer.

## Working in the other agent's lane

Lanes are in `agents/README.md`. An agent works outside its lane only when the maintainer asks
for it in the session (for example when the other agent has no usage left), or when a brief
names a shared file. When that happens:

- say so in a comment on the issue and in the checkpoint ("lane takeover");
- keep the other agent's conventions and tests;
- the lane's owner reviews the result at the start of its next session.

## If Linear is not connected

Do not stop. Write every Linear change you would have made under "Linear updates for the
maintainer" in your checkpoint. The maintainer or the next session applies them. Linear can
also answer with a temporary 502: list the issues before you retry a create, so that you do not
create a duplicate.

## Checkpoints

The "Next three actions" list names Linear ids (for example `[claude] WIL-26 T-008`).
