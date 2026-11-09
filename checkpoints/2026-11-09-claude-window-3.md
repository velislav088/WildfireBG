# Checkpoint: 2026-11-09, claude, window 3 (Codex out of usage)

## Waiting on the maintainer, in priority order

1. **M-19 (WIL-80):** paste the GTX 1660 result. WIL-75 stays In Review.
2. **M-07 (WIL-22):** demo review. A self-guided walkthrough is ready at the top of `docs/demo/README.md`.
3. **M-05 (WIL-25), due 12 November:** grid origin corner and landscape bounds.
4. **M-04 (WIL-31), due 18 November:** deployment. There is a new **question 6**: how laptop worker
   outputs reach the VM. See `docs/deploy-handoff.md` and the comment on WIL-31.
5. **WIL-74, PR #79:** approve the redesign screenshots. This blocks all stretch work (item 7).
6. **WIL-52:** read the presentation. **PR #101 was merged in window 2**, before this window's
   instruction to wait for your review. Changes go in a follow-up PR. WIL-52 stays In Review.
7. **M-08 (WIL-41), due 20 November:** report format.
8. **M-09 (WIL-42), due 26 November:** go or cut for the Kresna comparison. The perimeter is ready.
9. M-01, M-02, M-17, M-18: untouched, still yours.

- **Agent:** claude
- **PR(s) merged, all checks green (GPU skipped by design), `main` green after each:** #103, #104, #73,
  and this checkpoint.

## Done, by item

- **Items 1 to 3:** nothing new to act on (no result, no review comments).
- **Item 4, WIL-40 (In Progress), #103:** new report section 8, "How it was built": 15 ADRs, the
  contracts, the CI jobs, and test cases counted from the source (GoogleTest 69, pytest 53, Vitest 24,
  Playwright 7, unittest 46). Future work is now section 9. A first draft named the AI agents; I
  removed that before the commit, per the no-AI-attribution rule.
- **Item 5, WIL-50 (In Progress):** the new section's counts were verified at c01a990 (comment on
  WIL-50). The earlier list of checks is in #100.
- **Item 6:** waits for M-09 (not due until 26 November). Nothing changed.
- **Item 7:** blocked on #79.
- **Item 8, WIL-59: Done** (#73 merged, all acceptance met). WIL-71 not started.
- **Item 9:** `docs/deploy-handoff.md` (#104). It lists M-04 dependencies, ordered steps for T-014,
  T-023 and T-024, and four gaps in `api/`: outputs stay where the worker runs; no GPU-first claim
  order; no retry limit on expired leases; landscapes needed on every worker. Nothing in `api/` or CI
  was changed. WIL-39, WIL-48 and WIL-49 states are untouched.

## Linear

- Comments on WIL-40, WIL-50, WIL-31, WIL-52 and WIL-59.
- The integration set WIL-52 to Done when #103 merged; I restored it to In Review.

## Next

1. [claude] When #79 is approved: merge it, then WIL-66 and WIL-67 (stop starting new ones on 27 November).
2. [claude] Report: cite `docs/model/sensitivity.md` in section 2. Add the Jaccard result or the cut
   after M-09.
3. [claude] WIL-71 T-040 plausibility check, if time allows.
