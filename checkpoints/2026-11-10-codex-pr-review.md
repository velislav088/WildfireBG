# Checkpoint: 2026-11-10, codex, pull request review

- **Agent:** codex
- **Session length:** review and cleanup session
- **Sprint:** 1
- **Branch(es):** `ci/T-054-gpu-job-engine-inputs`, `fix/T-054-gpu-gate-review`
- **PR(s):** #113; also reviewing #114 and #79 at the maintainer's request.

## Done this session

- Reviewed the GPU gate in #113. A real Git fixture reproduced a missed engine change:
  renaming `sim/input.cpp` to `docs/input.cpp` reported `changed=false`.
- Disabled rename detection for the path list so both old and new paths are checked.
- Added four regression tests that execute the actual workflow step, covering renames,
  documentation-only and empty diffs, engine input paths on pushes and PRs, and unknown bases.
- Left the GPU job's event restriction and runner guard unchanged.

## Decisions made or changed

None. The maintainer requested review and cleanup of the open pull requests, prioritizing
#113, #114 and approval of #79. Existing task scope and dependency policies still apply.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- Before the fix: four gate tests ran; the rename regression failed as expected.
- After the fix: `python -m unittest discover -s scripts/ci -p 'test_gpu*.py' -v`:
  six tests passed, including the Windows runner process-boundary test.
- `bash scripts/check_spdx.sh`: passed (99 source files).
- `bash scripts/check_commits.sh origin/main HEAD`: passed for the existing PR commits.
- `git diff --check`: passed.

## Blockers and open questions

- #113 needs fresh PR CI after this review commit, then merge before #114.
- Main CI must finish green before the related Linear issue is Done.

## Proposals outside scope

None.

## Next three actions

1. [codex] WIL-91 T-054: merge #113 after fresh CI; check the GPU job is skipped on main.
2. [codex] Review and merge planning PR #114 after #113.
3. [codex] WIL-74 T-041 and WIL-94 T-055: finish redesign review and dependency triage;
   record the final outcomes in a follow-up checkpoint.

## Notes for the next session

The main checkout has existing unrelated local changes and was left untouched. Review work
uses a separate worktree. API dependency PRs are held by T-055 until T-045 and T-046 land;
major web dependency migrations are deferred by that same issue.
