# ADR-0007: Agent collaboration, checkpoints and handoffs

- **Status:** Accepted
- **Date:** 2026-11-08

## Context

The maintainer works with two AI coding agents (Claude Code and OpenAI Codex) on two
subscription plans, often asynchronously. Neither agent shares memory with the other
or with the maintainer's chat history. Anything not in the repository is invisible to
the next session.

## Decision

- **The repository is the only handoff medium.** Work is picked up by reading files,
  never by relying on chat history.
- **Briefs:** each unit of work is a task file in `agents/tasks/active/` (format in
  `agents/tasks/TEMPLATE.md`). Completed briefs move to `agents/tasks/done/`.
- **Checkpoints:** every working session ends with a dated file in `checkpoints/`
  (template `checkpoints/TEMPLATE.md`): what was done, decisions changed, blockers,
  next three actions, and which agent should take them. The next session reads the
  latest checkpoint first.
- **Tracking:** Linear (team WIL, project "WildfireBG: tournament build") carries milestones
  (sprints), agent and area labels, priorities, due dates and blocking relations. Each issue
  links to its brief. This replaces the GitHub Project board (changed 8 November 2026; see
  `agents/shared/linear-workflow.md`).
- **Ownership:** each agent owns a module (see `AGENTS.md` and `CLAUDE.md`). Shared
  areas (`docs/`, `agents/`, `.github/`) are changed through PRs that name the affected agent.
- **Review:** the agent that did not write a change reviews it, when available. The
  maintainer merges everything and approves contract changes.
- **Locked decisions:** `agents/shared/do-not-touch.md` lists decisions and paths agents
  may not change without an ADR.

## Consequences

- Each session starts slower (reading the docs). This is intentional and bounded.
- Agents must keep the docs current, which is part of definition of done.
- Parallel work is safe because modules have owners and contracts.

## Alternatives considered

- **Chat-based handoffs.** Lost between sessions and between models.
- **Jira, Linear or Notion.** A second source of truth that the agents cannot read from
  the repository.
