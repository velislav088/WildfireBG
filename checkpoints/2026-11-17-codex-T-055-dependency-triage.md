# Checkpoint: 2026-11-17, codex, dependency floor triage

- **Agent:** codex
- **Session length:** ongoing sprint session
- **Sprint:** 1
- **Branch(es):** `chore/T-055-dependency-triage`
- **PR(s):** replacement from this branch; originals #85/#87/#89/#91 stay open until integration

## Done this session

- Verified T-045/T-046 are merged. Read all nine T-055 PR states and the five
  major-version closure comments. They remain closed/deferred; no web migration.
- Combined exactly the four remaining API floor-only diffs into one task branch
  from current main, retaining every upper cap. Original bot branches untouched.
- Restored brief and wrote the nine-row decision record with official release
  references. A replacement avoids multiple task branches and stale CI evidence.
- Installed a dedicated venv with exact FastAPI 0.162.0, psycopg/binary 3.3.8,
  pyproj 3.8.0 and Ruff 0.17.4. Shared editable install never repointed.
- Current main gained Claude Code's #148 after independent rereview. Verified
  its saved CPU/CUDA records and posted the rereview; its merge CI is now green.

## Decisions made or changed

- No architecture change. Apply the existing floor-raise/major-deferral policy.
- Four originals are superseded only after the replacement passes review/CI and
  merges; do not close them from an unmerged proposal.

## Contracts touched

- `docs/api.md`: none.
- `docs/engine-interface.md`: none.
- `config/spread_model.yaml`: none.

## Tests and checks

- Exact installed floors printed and verified; pip check reports no broken requirements.
- Ruff/format pass with Ruff 0.17.4; full API 213 passed, 3 skipped in 95.70 s,
  one existing Starlette/httpx warning. PG_BIN set; worktree-local basetemp.
- Local Python 3.14.6; hosted CI independently checks Python 3.12 and normally
  resolved dependencies. Do not claim local results are that environment.
- No runtime source changed; no tautological dependency-string tests added.
- Before push, rebase onto latest main; green final-head CI and Claude review
  remain required. No dependency merge claimed yet.

## Blockers and open questions

- Claude review and hosted final-head CI. Original closures and main CI follow merge.
- Deployment still waits on tailnet access and the T-062 prerequisite clarification.
- ADR-0026/#149 and ADR-0027/#150 wait for manager acceptance.

## Proposals outside scope

- Security advisory scanning belongs to T-079/T-077; major migration work stays deferred.

## Next three actions

1. [claude] WIL-94 T-055: review the combined floor-only task PR.
2. [codex] WIL-94 T-055: merge only on final green checks/review, close superseded
   originals with reasons and verify main CI before Done.
3. [codex] WIL-118 T-079: public-readiness/history and runner-boundary audit.

## Notes for the next session

- T-056 documentation merged in #147 but issue remains In Progress for real logon.
- #143 is reviewed and green but draft for real two-machine acceptance.
- No source/credential, live host, port or external-account changes in this task.
