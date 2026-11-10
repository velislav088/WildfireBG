# Checkpoint: 2026-11-10, claude, T-049 Bulgarian report

- **Agent:** claude
- **Sprint:** 2 (early)
- **Branch(es):** `docs/T-049-bulgarian-report`
- **PR(s):** see WIL-87

## Done this session

- First full draft of the Bulgarian report: `docs/report/bg/report.md`, nine sections, two figures, about 1,700 words, **4 A4 pages** when built.
- `scripts/docs/build_pdf.mjs report`: Markdown subset to HTML to A4 PDF with headless Chromium and the IBM Plex Sans variable font (Latin and Cyrillic) from the web dependencies. Prints the page count and open `[TODO]` markers and fails above 5 pages. The `brochure` target is for T-050.
- CI: one step builds the PDF in the `web-e2e` job and uploads it as `report-bg-pdf` (CI is Codex's lane: please review the step).

## Decisions made or changed

- none (ADR-0020 already holds the decision).

## Contracts touched

- none.

## Tests and checks

- Build run locally: `dist-docs/report-bg.pdf: 4 page(s), 4 open [TODO] marker(s)`. Layout checked from a rendered image of the print HTML (figures, tables, Cyrillic glyphs).
- The numbers were compared by eye with the English report; section 6 uses the numbers of PR #118 (T-011b), so **merge #118 first**.

## Blockers and open questions

- Maintainer (M-10): read the Bulgarian text; terms I was unsure of are listed in the PR.
- Open `[TODO]` markers: public address (T-014), the queue and workers paragraph (only merged code, after T-045/T-046/T-024), test counts at the freeze (T-015).
- Report file format and brochure format are still open on M-01.

## Proposals outside scope

- None.

## Next three actions

1. [maintainer] [WIL-87] Merge #118, then this PR; read the Bulgarian text for M-10.
2. [claude] [WIL-88 T-050] Brochure, reusing `build_pdf.mjs` (add a `brochure` target, exactly 2 pages).
3. [claude] [WIL-89 T-051] Step 2 after #115 is approved and the laptop runner is online.
