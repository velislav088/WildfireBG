# T-015: Final pass on model and report facts

- **Status:** In progress (two interim passes merged, #100 and #103; the final pass is after the freeze)
- **Owner:** agent:claude
- **Sprint:** 3
- **Depends on:** the feature freeze (M-15); T-042 for the GTX 1660 statements; T-014 for the public address
- **Linear issue:** WIL-50
- **Related ADRs:** ADR-0020
- **Branch:** `docs/T-015-final-facts`

Written from Linear WIL-50 on 12 November 2026, because the issue was taken on 9 November without a
brief. The acceptance criteria are the issue's, unchanged.

## Goal

Every statement in `docs/model/` and `docs/report/` is true of the code on `main` at the freeze tag.

## Scope

**In scope**

- `docs/model/`, `docs/report/` (the English source and `bg/`), `docs/brochure/`,
  `docs/presentation/`. A fact changes in the English report first, then in the Bulgarian texts,
  in the same pull request (ADR-0020).

**Out of scope**

- Code. A bug found in code goes to the maintainer, not into this pull request.

## Acceptance criteria (WIL-50)

- [ ] Each number, parameter and file path in the report and model docs was checked against the
      code, config or a benchmark file. A list of checks is in the PR.
- [ ] Model version and parameter table match `config/spread_model.yaml`.
- [ ] Known limitations and future work are complete and consistent with `docs/plan.md`.
- [ ] No claim of validation unless T-011 produced a number.
- [ ] Only documentation changes. A bug found in code goes to the maintainer, not into this PR.

## How to test

Count the test cases named in report section 8 again from the test sources, compare the tables
copied from `docs/model/benchmarks.md` with that file, and build both PDFs (`scripts/docs/`). The
Bulgarian report must stay within 5 pages with no open `[TODO]` marker.

## Notes for the agent

- Not verifiable on 12 November: the GTX 1660 statements (T-042, M-19), the public address
  (T-014) and the paragraph on distributed workers (T-045, T-046). Write each only from merged
  code or a recorded result.
- After the freeze there are no code changes unless the maintainer approves a fix for a
  demo-breaking bug.

## Done when

Definition of done holds and the criteria above are met at the freeze tag.
