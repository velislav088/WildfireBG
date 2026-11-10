# Checkpoint: 2026-11-10, codex, brochure review correction

- **Agent:** codex
- **Sprint:** 2
- **Branches:** `fix/T-050-review-brochure`, `docs/T-050-marketing-brochure`
- **PR:** #122

## Done this session

- The maintainer requested review and merge of #122 and #124. Reviewed in a fresh worktree
  from current main `d81f6c3`; the #119 build prerequisite is already merged.
- Independent source review and fresh PDF inspection reproduced #122's print-resolution
  failure: a native 600 × 520 px map was enlarged to about 87 dpi. It now prints at 100 mm
  width with its full aspect ratio, about 152.4 dpi in both directions. No pixels were created.
- Corrected wording that suggested editable terrain, identified the one-thread benchmark
  comparator, printed its source and hardware on side 2, and restored the or-later licence wording.
- Kept the exact English adapted-DEM attribution notice already required by the repository.
  Other dataset credits and the explicitly permitted public-address/QR placeholders remain.
- Added small rendered previews of both PDF sides, each below 500 kB, for the maintainer's
  wording and appearance review. No PDF is committed.

## Decisions made or changed

None. The targeted brochure-lane review correction follows the maintainer's explicit request.
M-01 format confirmation and M-10 final terminology approval remain human decisions.

## Contracts touched

None.

## Tests and checks

- Fresh brochure build: exactly two A4 pages, two permitted TODOs. Both pages and grayscale
  page 1 inspected. Native map image is complete; print geometry measures 152.406 dpi horizontally
  and 152.413 vertically. Both pages have no overflowing descendants or scroll-height overflow.
- Independent PDF structural check: two A4 pages; font programs or Type3 glyph streams embedded.
- Exercised the real CLI with temporary one-page and three-page source: both rejected with
  process status 1. Restored exact source in a finally block; the two-page brochure passed again.
- Report target still builds to five pages and four permitted TODOs. The #124 text addition
  also built to five pages in the temporary combined integration tree.
- CI workflow review: both targets build from root using existing web fonts/Chromium and upload
  `competition-pdfs`; report path and five-page limit remain unchanged.
- Diff whitespace checked. Refreshed exact-head PR CI and main CI are required after push.

## Blockers and open questions

- Wait for refreshed CI before the authorized merge. No scope or model parameter changed.
- Public address and QR await T-014 as the brief permits; final format and wording remain M-01/M-10.

## Proposals outside scope

None.

## Next three actions

1. [codex] WIL-88 T-050: merge #122 after refreshed CI and verify main before marking Done.
2. [codex] WIL-71 T-040: complete scientific wording corrections, review and CI for #124.
3. [maintainer] M-10: review the two linked brochure previews and final Bulgarian wording.

## Notes for the next session

Review used `WildfireBG-review-122-124`; the dirty primary checkout and other authors' worktrees
were preserved. Generated PDFs and temporary guard scripts stay local. Final merge and CI results
will be recorded in the completion checkpoint and task comments.
