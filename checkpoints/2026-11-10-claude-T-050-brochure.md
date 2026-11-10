# Checkpoint: 2026-11-10, claude, T-050 brochure

- **Agent:** claude
- **Sprint:** 2 (early)
- **Branch(es):** `docs/T-050-marketing-brochure`, stacked on `docs/T-049-bulgarian-report` (#119)
- **PR(s):** see WIL-88. Merge #119 first; the PR base is the T-049 branch.

## Done this session

- Brochure in Bulgarian: `docs/brochure/brochure.html`, one A4 sheet, two sides, with the app's colours and type, a real Kresna result with its legend, three benefits, four steps, the CPU/GPU equivalence fact, the honest limit and the data attribution.
- `scripts/docs/build_pdf.mjs brochure` builds `dist-docs/brochure-bg.pdf` and fails unless it has exactly 2 pages. CI builds both PDFs and uploads them as `competition-pdfs` (CI step: Codex to review, like #119).
- Reviewed #120 (T-051, Codex's takeover) as engine owner and ran the full suite on the RTX 5050: 85/85 passed.
- Addressed the review comments on #118 and #119.

## Decisions made or changed

- none.

## Contracts touched

- none.

## Tests and checks

- Brochure build: `2 page(s), 2 open [TODO] marker(s)`; layout checked from a rendered image of both sides.

## Blockers and open questions

- Public address and QR code (T-014): two `[TODO]` markers. The QR must be generated from the real address and scanned.
- The map crop is 600 px wide and prints at about 90 dpi; replace it with a larger screenshot of the deployed site (acceptance criterion: 150 dpi or more). Not met yet.
- Brochure format still open on M-01.
- Maintainer (M-10): approve the Bulgarian wording and the look.

## Proposals outside scope

- None.

## Next three actions

1. [maintainer] [WIL-88] Re-review #118, then #119, then the brochure PR.
2. [claude] [WIL-88] After T-014: real screenshot, QR code, address.
3. [codex] [WIL-83 T-045] Run outputs in PostgreSQL (the critical path).
