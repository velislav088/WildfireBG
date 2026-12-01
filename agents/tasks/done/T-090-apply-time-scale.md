# T-090: Apply the approximate time scale

- **Status:** Done (#144)
- **Owner:** agent:claude (docs lane)
- **Sprint:** 1
- **Depends on:** T-060 (ADR-0023 merged)
- **Linear issue:** WIL-136
- **Related ADRs:** ADR-0023, ADR-0021 (its "Unit" clause is amended), ADR-0024
- **Branch:** `docs/T-090-apply-time-scale`

## Goal

ADR-0023 (approximate minutes, option B) is accepted. After this task the config, the model version, the
engine test, the model documents, the report and the Q&A all say the same thing, and nothing in the
repository still calls 60 s the current value or says a step may never be shown as time.

## Scope

**In scope.** `config/spread_model.yaml` (`time_step_s: 12`, its comment, the next provisional model
version); `sim/tests/test_inputs.cpp` (the literal `time_step_s: 60` and the model version in
`Config.InvalidConfigsAreExitTwo`); `docs/model/spread-model.md` (step rule, a row in the parameter
history), `plausibility.md`, `validation.md`; `docs/engine-interface.md` (the unit sentence in the words
of ADR-0023 point 4); `sim/README.md`; `agents/shared/glossary.md`; `docs/report/report.md`,
`appendix.md`, `bg/report.md`, `bg/numbers.md`; `docs/presentation/qa.md` (question 9 and the
plausibility answer), `outline.md`, `real-vs-simplified.md`; `docs/demo.md`;
`docs/model/plausibility-results.json` regenerated with `scripts/data/plausibility.py` (13 lines
change, the implied durations do not); `scripts/data/test_time_scale.py` added to CI.

**Out of scope.** Any change to the spread rule or its probabilities. The web app (T-053 owns
`formatMoment`). A scale per fuel.

## Acceptance criteria

- [ ] Engine tests pass. The two rasters of the reference run are byte-identical to the hashes in
  ADR-0023 point 3; `run_manifest.json` differs only in `config_sha256` and the model version.
  `FixtureLandscape.RunsEndToEndWithFixtureRequest` passes unchanged.
- [ ] The GPU job runs and passes (the laptop runner must be online before the merge).
- [ ] A search for `time_step_s`, "calibrated" and "nominal" finds no statement that contradicts
  ADR-0023.
- [ ] The Bulgarian sentence of basis (ADR-0023 point 7) is in the Bulgarian report, with "м/с" as the
  report writes it, and is marked for the maintainer's approval (M-10). The Bulgarian report stays
  within its page limit.

## Notes for the agent

- **Two conditions from the review of ADR-0023.** T-053 must not show minutes before this task has
  merged. This task must land before the feature freeze of 27 November; due 19 November.
- English first, then Bulgarian, in the same pull request (ADR-0020).
- Reviewer: Codex, or an independent Claude review under the 12-hour rule.

## Done when

The pull request is merged under the rule in `agents/README.md`, the Linear issue is Done, and the
brief is moved to `agents/tasks/done/`.
