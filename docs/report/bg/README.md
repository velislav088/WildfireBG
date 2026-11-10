# Bulgarian report (ADR-0020)

`report.md` is the report for the jury: **at most 5 A4 pages, in Bulgarian**. It is written from the
English report (`../report.md` and `../appendix.md`), which stays the fact-checked source.

## Rules

- Every number here appears in the English report or its appendix with the same value. When a fact
  changes, change the English text first, then this one, in the same pull request.
- It is shorter than the English report on purpose: the current text and two figures fill five
  pages at 11 pt. Filling the placeholders may require trimming other text. Do not shrink the font
  to fit more.
- Terms follow the Bulgarian UI (`web/src/i18n/locales/bg/common.json`): терен, начална точка, вятър,
  вероятност за изгаряне, симулирани пожари.
- No AI tool is named as an author. Open `[TODO ...]` markers are filled in later (public address after
  T-014, test counts after the freeze, queue and worker text after T-045, T-046 and T-024).
- `numbers.md` lists each number and its English source.
- Section 6 quotes `../../model/validation.md` unchanged.

## Build

```
cd web && npm ci && npx playwright install chromium     # once
cd .. && node scripts/docs/build_pdf.mjs report          # writes dist-docs/report-bg.pdf
```

The script prints the page count and the number of open `[TODO]` markers, and **fails above 5 pages**.
The PDF is not committed (`dist-docs/` is ignored). CI builds it on every pull request and uploads it as
the artifact `competition-pdfs` (with the brochure); the final PDF is attached to the release.
