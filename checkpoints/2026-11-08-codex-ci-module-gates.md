# Checkpoint: 2026-11-08, codex, CI module gates

- **Agent:** codex
- **Session length:** focused CI repair during T-002
- **Sprint:** 0
- **Branch(es):** `fix/T-002-ci-module-gates`
- **PR(s):** linked by this branch's pull request

## Done this session

- Diagnosed existing main CI failures: hashFiles is unavailable in job-level if.
- Maintainer explicitly approved a separate .github/workflows/ci.yml fix.
- Detect module manifests after checkout in repo-checks, expose job outputs, and
  gate API, web, engine and GPU jobs through those outputs.

## Decisions made or changed

- None. Existing module commands, GPU event policy and release workflow preserved.

## Contracts touched

- `docs/engine-interface.md`: none.
- `docs/api.md`: none.
- `config/spread_model.yaml`: none.

## Tests and checks

- Existing main workflow runs failed before jobs started (run 42523764540).
- GitHub's contexts reference confirms hashFiles is allowed in step conditions,
  but not job conditions: https://docs.github.com/en/actions/reference/workflows-and-actions/contexts.
- git diff --check; CI run on the PR is the execution check before merge.
- Module availability: current foundation has no sim/CMakeLists.txt,
  api/pyproject.toml or web/package.json, so all three outputs are false.

## Blockers and open questions

- T-002 and T-003 need the repaired workflow before their CI can execute.

## Proposals outside scope

- None; maintainer approved this focused workflow exception.

## Next three actions

1. [codex] T-002: finish the independent API review, push and merge with green CI.
2. [codex] T-003: implement the map and i18n with mocked API responses.
3. [codex] T-007: add fixture-backed overlay after T-003; T-006 follows when
   T-001, T-002 and T-004 have merged.

## Notes for the next session

- Main API work stays in the separate WildfireBG checkout. CI repair worktree is
  C:/Users/Gigabyte/Projects/WildfireBG-ci.
