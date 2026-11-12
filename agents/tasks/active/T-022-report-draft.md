# T-022: Draft the project report

- **Status:** In progress (English draft done; length and language decided on 10 November: at most 5 A4 pages in Bulgarian, ADR-0020. The Bulgarian report is T-049)
- **Owner:** agent:claude
- **Sprint:** 2
- **Depends on:** M-08 (WIL-41) for length and format only; T-011 (WIL-36) for the validation result
- **Linear issue:** WIL-40
- **Related ADRs:** none
- **Branch:** `docs/T-022-report-draft` (merged, #36), `docs/T-022-figure-architecture` (merged, #38),
  `docs/T-022-report-review` (fact review)

Written from Linear WIL-40. The acceptance criteria are the issue's, unchanged.

## Goal

A first full draft of the documentation the competition requires, written so that the maintainer can
defend every sentence in the Q&A.

## Scope

**In scope**

- `docs/report/` in Markdown: problem and who uses it, the model and its limits, architecture (engine,
  API, web), the CPU/GPU design and the equivalence result, the data and its licences, validation
  status, how to run it, future work.
- Figures: architecture diagram and a screenshot of the overlay.
- Every number comes from a checkpoint, a benchmark file or a test, and links to it. No number from memory.

**Out of scope**

- The presentation (T-026, WIL-52). Starting T-011 (waits on M-09, WIL-42).
- Tuning the length to a page count before M-08 (WIL-41) decides it.

## Acceptance criteria (WIL-40)

- [ ] About 5 pages of body text (length confirmed in M-08), with the sections above.
- [ ] Every claim of measurement links to its source file.
- [ ] Limitations are stated plainly: provisional parameters, one fire, no live weather.
- [ ] The maintainer has read it once and marked what he cannot explain (becomes Q&A prep in T-026).

## Remaining work

- Length and format once M-08 is decided. A provisional split (core `report.md` of about 5 pages,
  extended `appendix.md`) is in place; adjust it to the confirmed length and format.
- Done: Figure 1 (#38), Figure 2 (#42), fact review against code, config, benchmarks and demo evidence.
- Done on 10 November: section 6 with the comparison result (T-011b, #118). Appendix E says it is a
  poor comparison, not a validation.
- The maintainer's read-through: mark every sentence you cannot explain. It feeds T-026.
- Section 7 with the hosted address and runbook after T-014.
- A paragraph in section 3 on workers on several machines, written only from merged code
  (after T-045 and T-046).

## How to test

Link and number check: every relative link resolves to a file and heading, and the tables copied from
`docs/model/benchmarks.md` match it verbatim.
