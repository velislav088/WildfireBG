# T-026: Presentation outline and Q&A preparation

- **Status:** In review (merged in #101; one criterion waits for the maintainer's read-through of the report)
- **Owner:** agent:claude
- **Sprint:** 3
- **Depends on:** T-022 (the maintainer's read-through); T-042 for the GTX 1660 answer
- **Linear issue:** WIL-52
- **Related ADRs:** ADR-0020
- **Branch:** `docs/T-026-presentation-outline` (merged, #101)

Written from Linear WIL-52 on 12 November 2026, because the issue was taken on 9 November without a
brief. The acceptance criteria are the issue's, unchanged.

## Goal

The maintainer can present for 10–15 minutes and answer the three standard questions: what does it
solve, how does it solve it, where is it used.

## Scope

**In scope**

- `docs/presentation/outline.md`, `docs/presentation/qa.md` and
  `docs/presentation/real-vs-simplified.md`.

**Out of scope**

- The slides themselves (M-12: the maintainer builds them, or asks for them in a separate step).

## Acceptance criteria (WIL-52)

- [x] An outline with timings (10–15 minutes), one message per slide, and speaker notes in plain
      language.
- [x] A list of at least 25 likely questions with short, true answers: model, randomness, why GPU,
      why CPU reference, how equivalence was tested, data, limits, validation, licence, why no
      accounts, what is future work.
- [ ] Answers rely only on facts in the report. Anything the maintainer marked as not understood in
      T-022 has a plain explanation.
- [x] A one-page "what is real and what is a simplification" sheet.
- [x] Slides themselves are built by the maintainer or on request in a separate step (M-12).

## How to test

Every answer in `qa.md` cites a report section that exists and says the same thing.

## Notes for the agent

- Two answers were flagged on 9 November to update when results exist. The GTX 1660 answer
  (`qa.md`, question 21) still waits for T-042.
- **Stale on 12 November: the comparison with the 2017 fire.** The result is merged (#118): report
  section 6 gives a Jaccard index of 0.00 at the 0.5 threshold and calls it a poor comparison, not
  a validation. Three presentation files still say the comparison is "the next step": `qa.md`
  question 24, `outline.md` slide 10 (table row and speaker note) and the "Accuracy" row of
  `real-vs-simplified.md`. Update all three from report section 6 and `docs/model/validation.md`,
  quoting the numbers unchanged. This is the next work on this issue and does not need the
  read-through.
- Write for someone aged 18 presenting to a jury. Say "where it could be used", not "where it is
  used", unless the report has a source.

## Done when

Definition of done holds and the open criterion is met after the maintainer's read-through.
