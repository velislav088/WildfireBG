# Bulgarian documentation (ADR-0020, Appendix 1 of the regulations)

`report.md` is the documentation for the jury and the registration: **at most 5 A4 pages, in
Bulgarian**, in the structure of Appendix 1: 1. ТЕМА, 2. АВТОРИ, 3. РЪКОВОДИТЕЛ, 4. РЕЗЮМЕ with 4.1 to
4.7. A4, Times New Roman 12 pt, line spacing 1.5. It replaced the report of T-049 on 17 November (T-081).
It is written from the English report (`../report.md` and `../appendix.md`), which stays the fact-checked
source.

## Rules

- Every number here appears in the English report or its appendix with the same value
  (`numbers.md`). When a fact changes, change the English text first, then this one, in the same pull
  request.
- Terms follow the Bulgarian UI (`web/src/i18n/locales/bg/common.json`): терен, начална точка, вятър,
  вероятност за изгаряне, симулирани пожари.
- Section 4.2 states the roles honestly, including the use of AI coding agents under the author's
  direction. The checkbox of Appendix 4 is the maintainer's decision (M-25), not this file's.
- No `[TODO ...]` marker is open. The address is the public site (Tailscale Funnel, no domain); the test
  counts are the definitions of `docs/testing.md`, not results of a run. Terms: a simulation (симулация) is one
  submitted run, as in the interface; the 500 random fires inside it are "симулирани пожари".
- Figure 3 (`figures/cluster-page.png`) is a screenshot of the live `/cluster` page of 2 December 2026. Retake it
  before printing if the laptop is on and all three machines should show as running.
- Phone and e-mail placeholders for the maintainer: `{{author_phone}}`, `{{author_email}}`, `{{mentor_phone}}`,
  `{{mentor_email}}` (fill `contacts.local.json`).
- **Phone numbers and e-mail addresses are never committed.** The text holds `{{author_phone}}`,
  `{{author_email}}`, `{{mentor_phone}}` and `{{mentor_email}}`. The build fills them from
  `contacts.local.json` (untracked; the shape is in `contacts.example.json`) or from the file named by
  `WILDFIRE_DOC_CONTACTS`. Without one, they stay visible as `[TODO: ...]` markers.
- The project name is in `project.json` and nowhere else (M-22). The PDF and the .docx are named after it.

## Build

```
cd web && npm ci && npx playwright install chromium     # once
cd .. && node scripts/docs/build_pdf.mjs report          # writes dist-docs/<project name>.pdf
python -m pip install -r scripts/docs/requirements.txt     # once (python-docx, PyMuPDF)
python scripts/docs/build_docx.py                         # writes dist-docs/<project name>.docx
```

The PDF script prints the page count, the embedded fonts and the number of open `[TODO]` markers. It
**fails above 5 pages and when a font other than Times New Roman is embedded.** CI has no Times New Roman:
it sets `WILDFIRE_ALLOW_METRIC_FONT=1`, which accepts Liberation Serif (the same metrics, so the same
page count). **The file for the submission is built on the maintainer's machine without that variable.**
The PDF is not committed (`dist-docs/` is ignored). CI builds it on every pull request and uploads it as the
artifact `competition-pdfs`.
