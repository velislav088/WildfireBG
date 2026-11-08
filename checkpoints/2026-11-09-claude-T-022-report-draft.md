# Checkpoint: 2026-11-09, claude, T-022 report draft (structure)

- **Agent:** claude
- **Session length:** part of one session
- **Sprint:** 2
- **Branch(es):** `docs/T-022-report-draft`
- **PR(s):** T-022 PR (Linear WIL-40). WIL-40 stays open: this PR is the structure, not the final report.

## Done this session

- Read CLAUDE.md, `checkpoints/2026-11-09-claude-T-010-cuda-benchmark.md` and
  `agents/shared/linear-workflow.md`. Set WIL-40 to In Progress.
- `docs/report/report.md`: all eight sections from WIL-40 (problem and users, model and limits,
  architecture, CPU/GPU design and equivalence, data and licences, validation status, how to run,
  future work).
- Numbers: the speed and equivalence tables are copied verbatim from `docs/model/benchmarks.md`
  (checked by script: all 9 rows match). Every other number links to its source file (config,
  tile manifest, model spec, sources, benchmarks), and each was confirmed by grep in that file.
- The validation section says "not yet done" (T-011 waits on M-09). The data section uses the exact
  attribution text from `docs/data/ATTRIBUTION.md`, including the CC BY 4.0 land-cover citation.
- Length not tuned: a draft-status note at the top says M-08 (WIL-41) decides it.
- `agents/tasks/active/T-022-report-draft.md` written from the issue. `docs/report/outline.md` points to the draft.

## Decisions made or changed

- One file, `docs/report/report.md`, rather than one file per section, so it reads and exports as
  one document. Easy to split later if M-08 requires a format that needs it.

## Contracts touched

- None.

## Tests and checks

- Link check (script): every relative link in `report.md` resolves to an existing file and heading
  anchor. 0 problems.
- `scripts/check_commits.sh`: passed. No code changed, so the engine suite was not re-run.

## Blockers and open questions

- WIL-40 is blocked by M-08 (WIL-41) for length and format only.
- Section 6 waits on T-011 (WIL-36), which waits on M-09 (WIL-42).

## Proposals outside scope

- `docs/model/spread-model.md` still has the heading "(v0.1, provisional)" while the config is
  model 0.2-provisional. Small fix for T-015 (WIL-50), the final fact pass.

## Linear updates for the maintainer

Done directly in Linear this session:

- WIL-40: Todo → In Progress. PR link added after opening. Left In Progress (not In Review),
  because the PR is a partial draft and the issue needs M-08, the figures and the maintainer's
  read-through.

## Where I stopped

Stopped after the structure PR, as scoped. Not done: figures (drawn architecture diagram, overlay
screenshot), length tuning (M-08), the validation result (T-011), and the hosted address (T-014).

## Next three actions

1. [maintainer] WIL-41 M-08: confirm the documentation length and format, so WIL-40 can be tuned.
2. [maintainer] WIL-40: read `docs/report/report.md` once and mark what you cannot explain
   (acceptance criterion; it feeds [claude] WIL-52 T-026 Q&A prep).
3. [claude] WIL-40 T-022: add Figure 1 and Figure 2, then tune the length after M-08. Section 6 follows
   WIL-36 T-011 once WIL-42 M-09 is decided.

## Notes for the next session

- Rule for the report: copy numbers from source files and link them. After any edit, repeat the two
  checks: every relative link in `report.md` resolves to a file and a GitHub heading anchor, and every
  table row copied from `docs/model/benchmarks.md` appears in it verbatim. The check was an ad-hoc
  Python snippet, not committed; a committed version would be a small T-015 (WIL-50) addition.
