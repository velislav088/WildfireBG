# T-081: Documentation in the format of the regulations (Appendix 1)

- **Status:** In progress
- **Owner:** agent:claude (docs lane)
- **Sprint:** 2
- **Depends on:** none to start. The final build needs M-22 (the name), the feature freeze (screenshots) and
  M-10 (the maintainer's approval of the Bulgarian text).
- **Linear issue:** WIL-119
- **Related ADRs:** ADR-0020 (Bulgarian deliverables), ADR-0023 (time scale)
- **Branch:** `docs/T-081-appendix1-documentation`

## Goal

The documentation of at most five A4 pages follows Appendix 1 of the regulations exactly, so that it can
go into the registration package (T-084) and the paper folder. The maintainer decided on 17 November that
it **replaces** the Bulgarian report of T-049 (`docs/report/bg/report.md`); there is one Bulgarian text.

## Scope

**In scope**

- `docs/report/bg/report.md`: rewritten with the headings 1. ТЕМА, 2. АВТОРИ, 3. РЪКОВОДИТЕЛ,
  4. РЕЗЮМЕ with 4.1 to 4.7.
- `docs/report/report.md`: a short "Stages and roles" section, so that the Bulgarian 4.2 has an English
  source. `docs/report/bg/numbers.md` and `docs/report/bg/README.md`.
- `scripts/docs/build_pdf.mjs`: the report target in A4, Times New Roman 12 pt, line spacing 1.5; fails
  above five pages or when the PDF embeds a font other than Times New Roman; phone numbers and e-mail
  addresses come from an untracked local file; the output file is named after the project.
- `scripts/docs/build_docx.py`: the editable `.docx` copy from the same source.
- `docs/report/bg/figures/architecture-bg.svg`: its text in Times New Roman, so that the font check holds.
- `.github/workflows/ci.yml`: one step that installs Times New Roman on the runner, and the new PDF name in
  the artifact upload (shared file, named for Codex's review).
- `.gitignore`: the local contacts file.

**Out of scope**

- Any number that is not already in the English report. The brochure (T-082), the deck (T-083), the
  registration text (T-084).

## Acceptance criteria

- [ ] The PDF passes the build checks: at most five pages, Times New Roman only.
- [ ] Every number matches `docs/report/bg/numbers.md`.
- [ ] No phone number or e-mail address is committed. The committed source has placeholders.
- [ ] The maintainer approves the text (M-10).
- [ ] The screenshots are retaken after the feature freeze of 27 November.

## How to test

```
cd web && npm ci && npx playwright install chromium          # once
cd .. && node scripts/docs/build_pdf.mjs report               # dist-docs/<project name>.pdf
python scripts/docs/build_docx.py                             # dist-docs/<project name>.docx (needs python-docx)
```

The contacts come from `docs/report/bg/contacts.local.json` (untracked; shape in
`contacts.example.json`) or from the path in `WILDFIRE_DOC_CONTACTS`. Without it, the build prints
placeholders and counts them as open markers.

## Notes for the agent

- The maintainer gave the names, the school, the town and the mentor's position on 16 and 17 November (the
  comment on the Linear issue). Phone numbers and e-mail addresses never go into the repository.
- The name of the project is open until M-22: it is one constant in `scripts/docs/build_pdf.mjs`.
- "До пет листа" may mean five sheets. Keep to five pages, which satisfies both readings.
- Section 4.2 states the roles honestly, with one open sentence on the use of AI coding agents under the
  author's direction (the default agreed on 16 November). The Appendix 4 checkbox is M-25, not this task.
- Merge after T-090 (#144): this text already uses the time scale of ADR-0023.

## Done when

The definition of done holds, the pull request is merged under the rule in `agents/README.md`, and the
Linear issue is Done.
