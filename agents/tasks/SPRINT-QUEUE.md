# Sprint queue

The order of work for each agent. When you finish a task, merge its PR, move its brief to
`agents/tasks/done/`, close its issue, then take the next item for your agent. Do not skip ahead.
Items marked **brief pending** have no brief yet. Stop and ask the maintainer before starting one.

Sprint 0 runs 8–12 November. Sprint 1 runs 13–22 November. Sprint 2 runs 23 November to 1 December,
with feature freeze on 1 December. Sprint 3 runs 2–4 December.

## Claude Code

| Order | Item | Gate | Issue |
|------:|------|------|------:|
| 1 | ADR-0012 raster I/O decision | Maintainer accepts the ADR | #5 |
| 2 | T-001 CPU reference engine | ADR-0012 accepted | #1 |
| 3 | T-004 synthetic landscape generator | T-001 raster writer merged | #4 |
| 4 | T-005 CUDA kernels (brief pending) | T-001 and T-004 merged | — |

## Codex

| Order | Item | Gate | Issue |
|------:|------|------|------:|
| 1 | T-002 job API skeleton with fake engine | none | #2 |
| 2 | T-003 web map skeleton with i18n | none, mocked API first | #3 |
| 3 | T-006 engine adapter wired to the real CLI (brief pending) | T-001 merged | — |
| 4 | T-007 burn-probability overlay (brief pending) | T-006 merged | — |

## Rules for moving on

- Work only on the next open item for your agent. If it is blocked, write it in the checkpoint and
  ask the maintainer. Do not start the other agent's items.
- A brief marked pending must be written and approved before anyone starts it.
