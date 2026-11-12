# T-049: Bulgarian report (at most 5 A4 pages) and the PDF build

- **Status:** Done (merged in #119 on 10 November 2026; the maintainer's approval of the text is M-10)
- **Owner:** agent:claude
- **Sprint:** 2
- **Depends on:** none for the first draft; T-014, T-011b and T-015 fill three placeholders
- **Linear issue:** WIL-87
- **Related ADRs:** ADR-0020, ADR-0005
- **Branch:** `docs/T-049-bulgarian-report`

## Goal

The documentation the competition requires exists: a report in **Bulgarian**, **at most 5 A4
pages**, built to a PDF with one command. The maintainer confirmed the length and the language on
10 November 2026. The English report (`docs/report/report.md`) stays the fact-checked source.

## Scope

**In scope**

- `docs/report/bg/report.md` (the Bulgarian text) and `docs/report/bg/README.md` (how to build).
- A build script under `scripts/docs/` that turns the Markdown into an A4 PDF with headless
  Chromium.
- One CI step that builds the PDF and uploads it as an artifact (shared file rule in
  `agents/README.md`: name it in the PR for Codex's review).

**Out of scope**

- The brochure (T-050). Slides (M-12).
- Changing a fact: a fact changes in the English report first.
- Committing a PDF.

## Acceptance criteria

- [ ] `docs/report/bg/report.md` covers, in Bulgarian: the problem and the users; the model and its limits; the architecture (engine, API, web, queue and workers); CPU and GPU with the equivalence and speed results; data and licences; validation status; how to open and run it (public address and repository); future work.
- [ ] Every number in it appears in `docs/report/report.md` or `docs/report/appendix.md` with the same value. The PR lists the numbers and where each comes from.
- [ ] One command builds `report-bg.pdf` on A4 with a font that has Cyrillic, using headless Chromium from the `web/` Playwright install. The command and its prerequisites are in `docs/report/bg/README.md`.
- [ ] The build fails when the PDF has more than 5 pages.
- [ ] Figures (architecture diagram, overlay screenshot) have Bulgarian captions and are readable in a black-and-white print.
- [ ] The text does not name AI tools as authors and keeps the project's wording: an educational estimate, not an operational forecast.
- [ ] The PDF is not committed. CI uploads it as an artifact.
- [ ] Open points for the maintainer's review (terms he may want to change) are listed in the PR. M-10 is his approval.

## How to test

```
cd web && npm ci && npx playwright install chromium     # once
node scripts/docs/build_pdf.mjs report                  # writes dist-docs/report-bg.pdf, prints the page count
```

Open the PDF: A4, at most 5 pages, Cyrillic rendered with the chosen font, figures sharp.

## Notes for the agent

- **Length.** The English report is about 3,000 words and was written for "about 5 pages" plus
  an appendix. Five A4 pages with two figures hold about 2,000 to 2,300 Bulgarian words at a
  readable size (11 pt, normal margins). Write the Bulgarian report to that budget; do not
  shrink the font to fit. What does not fit stays in the English appendix, which the report may
  point to.
- **Not a line-by-line translation.** Write it as a Bulgarian text for the jury: what it
  solves, how it solves it, where it is used (the three standard questions in `docs/plan.md`).
- **Distributed applications.** The category is distributed applications. Give the queue, the
  workers on several machines and the atomic completion (ADR-0018, ADR-0019) their own
  paragraph. State only what is merged when you write; mark the rest as a placeholder.
- **Placeholders.** The public address (T-014), the Kresna comparison result (T-011b) and the
  final numbers (T-015, after the freeze). Mark each with a visible `[TODO: ...]` so the build
  can warn about them.
- **Terminology.** Reuse the Bulgarian terms of the UI locale files (`web/src/i18n/locales/bg/`)
  so the report and the app say the same words. List in the PR any term you were unsure of.
- **Build.** Markdown to HTML with a small converter, then `page.pdf({ format: 'A4' })` in
  Playwright's Chromium. Use a font with Cyrillic that is in the repository or installed by the
  script (the web app uses IBM Plex Sans with Cyrillic after T-041). Count pages from the PDF and
  exit non-zero above 5. Design the script to take a target name (`report`, later `brochure`),
  because T-050 reuses it.
- **Authorship wording.** `docs/report/report.md` section 8 ("How it was built") was written to
  follow the no-AI-attribution rule. Keep the same line. Whether the regulations require a
  statement about tools is an open question on M-01; do not answer it yourself.
- **SPDX.** The build script is a source file and needs the header. Markdown files do not.

## Done when

Definition of done holds, the criteria above are met, and the PR has the PDF page count and the
list of open terms for the maintainer.
