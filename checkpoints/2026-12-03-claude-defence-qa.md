# Checkpoint: 2026-12-03, claude, defence questions, demo path and fallbacks

- **Agent:** claude
- **Session length:** about 1.5 hours
- **Sprint:** 2
- **Branch(es):** `docs/T-090-defence-qa`
- **PR(s):** opened this session

## Done this session

- `docs/presentation/qa.bg.md` extended and corrected: 60 questions (was 48), regrouped by topic
  (idea and model, distributed design, reliability, security, performance, web, process, data and
  ethics, the hardest), with a map from the groups to the four scoring criteria so the mock sessions
  still draw one question per criterion. Every number is from a file in the repository, named next to
  the answer.
- Corrected outdated answers: load was "not measured" (now the short series of 12 runs), takeover
  time "not measured" (now 4 of 4 on 3 December and 2 of 4 on 2 December), personal data (now
  forgotten after 24 hours), test counts and the ADR count (26 in the index, the report still says 25).
- New in the same file: a five-minute demo path on the public site (`/`, `/map`, `/cluster`,
  `/how-it-works`, `/method`, the recorded failover table), what not to do live, a table "Ако нещо се
  счупи" (site down, worker offline, slow run, `429`, `503`, no network) and a list of eleven
  ПРОВЕРИ items the repository cannot confirm.
- Question numbers changed: `speaker-script.bg.md` now points at question 24 (was 36),
  `docs/submission/readiness.md` at questions 56 and 36 (were 42 and 40).
- `docs/presentation/numbers.bg.md`: current test counts and ADR count, and rows for the lease,
  claim delay, engine timeout, takeover, load test, request limits, address retention and the
  JavaScript budget.
- `docs/submission/readiness.md`: 26 records, 682 test definitions next to the dated 599 (the method
  page test in `web/src/test/learn.test.tsx` reads "599 test definitions" from this file), seven CI jobs, 12 axe tests,
  budget 126 KiB, load measured in a short series, 60 questions.

## Decisions made or changed

- none

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- `bash scripts/check_spdx.sh`, `python scripts/docs/testing_evidence.py --check`,
  `bash scripts/check_commits.sh origin/main HEAD` and the `scripts/docs` unit tests: see the PR.

## Blockers and open questions

- The Bulgarian report (`docs/report/bg/report.md` 4.5) still states 25 ADRs and the test counts
  76 / 155 / 152 / 58 / 27 / 131. The page budget is tight (about two lines left on page 5), so it was
  not changed here; question 52 tells the maintainer how to answer if a juror notices.
- The ПРОВЕРИ list at the end of `qa.bg.md` needs the maintainer: restart test (WIL-135), backup
  cron, `PUBLIC_BASE_URL`, nftables, Funnel port check, the run limit for the judging week, and the
  laptop worker at logon (WIL-95).

## Proposals outside scope

- Raise `WILDFIRE_RATE_LIMIT_PER_HOUR` to 120 for the judging week, as `docs/security.md` suggests,
  so a jury room behind one address does not run out of runs.

## Next three actions

1. [maintainer] Go through the ПРОВЕРИ list in `qa.bg.md` and correct the answers that depend on it.
2. [maintainer] Two timed mock sessions with `mock-sessions.md`, using the new question numbers.
3. [claude] After the defence, update the report's test and ADR counts if a new build is needed.

## Notes for the next session

- The branch name uses T-090 as the caller asked; the earlier T-090 brief in `agents/tasks/done/`
  is the time-scale task and is unrelated.
