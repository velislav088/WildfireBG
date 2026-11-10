# Checkpoint: 2026-11-10, codex, plausibility review corrections

- **Agent:** codex
- **Sprint:** 2
- **Branches:** `fix/T-040-review-plausibility`, `docs/T-040-plausibility-check`
- **PRs:** #124; prerequisite merge #122 completed as `f7edd77`.

## Done this session

- The maintainer requested review and merge of #122 and #124. Independent scientific/source
  review of #124 found no numerical blocker under the explicitly assumed dry-grass conditions.
- Verified the primary CSIRO grassland implementation: spread coefficients, 10 m open wind,
  moisture relation, curing formula and units agree. The CSIRO implementation attributes its
  curing factor to Cruz et al. (2015); corrected the prose/docstring attribution accordingly.
- Removed two unverified published forest ranges. The task explicitly permits unavailable
  sources to be reported as a limitation, but requires verified links and conditions for every
  published figure. No shrub/forest comparison is claimed.
- Corrected the causal explanation: the 0.95 per-neighbour probability cap is inactive in
  these flat-grass runs (maximum about 0.313). The separate one-eastward-column-per-step bound
  limits physical speed at a fixed step duration; a shorter step raises that physical bound.
  The measurements do not isolate the cause of the weak wind response or prove saturation.
- Corrected reproduction count to 32 engine processes (4 fuels × 4 winds × 2 step counts).
  Python changes are documentation only. No formula, measured result or model parameter changed.
- Final arithmetic review tightened the nominal-step slowdown claim from 4–7 to about 4–6 times:
  the published/nominal speed ratios at 3, 6 and 12 m/s are 5.0, 4.239 and 5.806. Updated the model
  write-up, English report, Bulgarian report and numeric source inventory consistently.
- Independent follow-up review cleared both findings. Integrated actual merged #122 main so
  final CI builds both competition PDFs with the new Bulgarian report summary.

## Decisions made or changed

None. The targeted model-lane review correction follows the maintainer's explicit request.
Any calibration still requires its own ADR, model version and approval.

## Contracts touched

None. `config/spread_model.yaml` is unchanged.

## Tests and checks

- Fresh MSVC Release CPU build of the current engine source succeeded; CTest passed **71/71**,
  no skips, including registered `plausibility_check` with pinned PyYAML installed.
- `python -m unittest discover -s scripts/data -p 'test_*.py' -v`: **39 tests passed**, no skips.
- Ran the complete plausibility script against the newly built current-source CPU engine
  (`engine_commit: cdb1021`): all sixteen scenarios and every committed JSON field match exactly.
  Earlier reproduction with the old baseline engine also matched; final evidence uses the fresh build.
- Bulgarian report rebuild: five A4 pages and four permitted TODOs. No PDF committed.
- Independent primary-source and corrected-diff review passed; diff whitespace checked.
- #122 corrected-head PR CI `42909635296` passed all five hosted jobs before merge. Its main CI
  and #124 refreshed exact-head/main CI remain pending at this checkpoint's commit time.

## Blockers and open questions

- Wait for fresh #124 head CI before merge; verify main CI including the GPU job before Done.
- Verified shrub/forest literature is still unavailable. The custom front measure, fixed weather
  and uncalibrated step are stated limitations, not hidden claims of validation.
- The integration prematurely marked WIL-88 Done on #122 merge; restored In Review while main CI runs.

## Proposals outside scope

None.

## Next three actions

1. [codex] WIL-71 T-040: merge #124 after fresh CI and verify main including GPU before Done.
2. [codex] WIL-88 T-050: verify #122 main CI and record completion.
3. [maintainer] M-10: review final Bulgarian wording/appearance in the linked brochure previews.

## Notes for the next session

Review workspace: `WildfireBG-review-122-124`. The CPU build reused pinned dependency source
directories from `WildfireBG-plan/sim/build/_deps`, with separate build outputs here. Ignored temporary
scripts/results and PDFs remain local; the primary dirty checkout and other worktrees were preserved.
GitHub CLI records the authorized review verdicts because connector write permission was unavailable.
