# Checkpoint: 2026-11-10, codex, comparison and report re-review

- **Agent:** codex
- **Sprint:** 2
- **Branches:** `fix/T-011b-review-layout`, `docs/T-011b-kresna-comparison`
- **PRs:** #118 and #119 re-reviewed; this correction is included in #118.

## Done this session

- The maintainer requested re-review of #118 and #119, then merges #118, #119, #116, #117.
  GitHub already records #116 merged at 16:52:26 UTC and #117 at 16:54:47 UTC, so their
  relative order is preserved but the requested four-PR order cannot be applied retroactively.
- Independent source reviews found the previous required fixes addressed in #118 at
  `3932f17` and #119 at `0e2eff5`, subject to fresh tests and visual checks.
- Visual inspection reproduced one remaining comparison-figure defect: the bottom legend
  overlapped both x-axis titles. Increased the plot's reserved footer band from 7% to 14%
  and regenerated the PNG from the existing primary and dir90 outputs. No input, score,
  threshold, ignition, wind or model parameter changed.
- Corrected the English report's residual claim that real-area matching had never been
  checked: the overlap was checked and poor, while parameters and step duration remain
  unvalidated. This is a targeted review correction in the model/report owner's lane.
- Rebuilt #119 integrated with current main and #118: five A4 pages, four allowed TODOs.
  Inspected all pages and grayscale versions of both figure pages. Cyrillic, 11 pt body,
  diagram labels and screenshot remain readable. M-10 terminology approval remains human work.

## Decisions made or changed

None. The existing merge authorization is explicit; no contract or product decision changed.

## Contracts touched

- `docs/engine-interface.md`: none.
- `docs/api.md`: none.
- `config/spread_model.yaml`: none.

## Tests and checks

- `python -m unittest discover -s scripts/data -p 'test_*.py' -v`: 37 passed, no skips,
  including all nine comparison cases and the same-shape, 100 km-shifted CLI regression.
- Recomputed all eleven existing run TIFFs against the observed raster: every committed
  JSONL value matches exactly, including hectares at thresholds 0.3, 0.5 and 0.7.
- Regenerated and visually checked `docs/model/figures/kresna-comparison.png`; legend,
  attribution and axis labels occupy separate bands.
- `node scripts/docs/build_pdf.mjs report`: five pages and four TODOs. Independent Poppler
  `pdfinfo` confirms five A4 pages; color and grayscale renders inspected.
- Source review verified headings 1-6 and prompt errors on unsupported Markdown, numerical
  source parity and CI build/upload wiring. Overflow failure still requires a synthetic check.
- Both original PR heads had all five hosted checks successful. #118 changes an engine
  input; the existing `wildfirebg-rtx5050` runner was verified online and idle before merge.
  Refreshed PR and merged-main CI are still required after this correction.

## Blockers and open questions

- Wait for refreshed CI before #118, then integrate and merge #119. Verify main CI after
  each merge, including #118's GPU gate. Do not mark tasks Done before green main CI.
- #119's four visible draft TODOs are allowed by its brief. Minor terminology and number
  inventory polish remain for M-10; no new required product work was inferred.

## Proposals outside scope

None.

## Next three actions

1. [codex] WIL-45 T-011b: complete fresh CI and merge #118, then verify main including GPU.
2. [codex] WIL-87 T-049: verify the overflow guard and rebuild after #118, then merge #119.
3. [maintainer] M-10: review final Bulgarian terminology and fill permitted draft placeholders
   when their deployment, queue and freeze prerequisites are available.

## Notes for the next session

The dirty primary checkout and other authors' worktrees were left unchanged. Review environment:
`WildfireBG-rereview-118-119`; original raster/run inputs: `WildfireBG-plan/data/`. PDF and
temporary review scripts are local only. This checkpoint records pre-merge evidence; GitHub
and the completion checkpoint will record final heads and main-CI outcomes.
