# Checkpoint: 2026-11-08, codex, T-002 contract question

- **Agent:** codex
- **Session length:** initial repository and contract review
- **Sprint:** 0
- **Branch(es):** `feat/T-002-job-api-skeleton`
- **PR(s):** none; implementation awaiting contract clarification

## Done this session

- Read AGENTS.md, the latest dated checkpoint, agents/README.md, every shared file,
  the role and workflow, SPRINT-QUEUE.md, and the T-002 brief in the required order.
- Confirmed T-002 has no gate and is the first open item in this lane (issue #2).
- Cloned the repository and created the task branch from main at 733ce84.
- Verified local commit identity and GitHub CLI identity are velislav088.
- Read both contracts, environment defaults, PR and checkpoint templates, and CI.
- No product code or contracts changed; no task acceptance criteria completed yet.

## Decisions made or changed

- None.

## Contracts touched

- `docs/engine-interface.md`: none. Exit 3 currently requires `landscape_error`.
- `docs/api.md`: none. Its stable error list omits `landscape_error`.
- `config/spread_model.yaml`: none.

## Tests and checks

- `git status --short`: clean before this checkpoint.
- `git config user.name`: velislav088.
- `git config user.email`: 156554141+velislav088@users.noreply.github.com.
- `gh api user --jq .login`: velislav088.
- No API or web module exists yet, so their checks have not run.
- Local Python executable is 3.14; `py -0p` reports no installed runtimes.
- Docker daemon is unavailable. PostgreSQL test setup remains to be established.

## Blockers and open questions

- Asked the maintainer whether engine exit 3 should use existing `engine_error`, or
  whether the contracts should be updated to add `landscape_error`. T-002 requires
  canned outcomes for every engine exit and tests for every stable API code, so
  implementing either mapping without a decision would violate a contract.
- Await that answer before implementing T-002. Do not edit either contract.

## Proposals outside scope

- Maintainer to reconcile exit 3 between the two contracts through the required ADR
  if adding a new stable API error is chosen.

## Next three actions

1. [codex] T-002: after the maintainer resolves exit 3, implement the API skeleton
   with fake-engine tests, PostgreSQL queue checks, and acceptance evidence; merge
   only after required local checks and CI pass.
2. [codex] T-003: implement the map skeleton and i18n on its own branch from latest
   main after T-002; its gate is open and it can use a mocked API.
3. [codex] T-007: after T-003 merges, implement the fixture-backed overlay; start
   T-006 when T-001, T-002 and T-004 have merged, otherwise report its gate and wait.

## Notes for the next session

- Checkout: C:/Users/Gigabyte/Projects/WildfireBG.
- Use REST `gh api repos/velislav088/WildfireBG/pulls` for PR creation and REST for
  merges. GitHub CLI network commands need the approved execution permission.
- T-006 is gated by T-001 and T-004; no real-engine overlay has been verified.
- User requested no attribution beyond the checkpoint template's agent field.
