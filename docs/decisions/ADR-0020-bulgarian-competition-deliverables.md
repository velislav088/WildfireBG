# ADR-0020: Competition deliverables are written in Bulgarian

- **Status:** Accepted
- **Date:** 2026-11-10
- **Deciders:** velislav088 (answers to M-08 given in the planning session of 10 November 2026)
- **Amends:** ADR-0005 (the sentence "Documentation for judges is in English.")
- **Related:** M-01 (WIL-23), M-08 (WIL-41), T-022 (WIL-40), T-049, T-050

## Context

ADR-0005 keeps the whole repository in English and says the documentation for judges is in
English. The maintainer confirmed the competition requirements on 10 November 2026:

- The documentation is **at most 5 A4 pages**, in **Bulgarian**.
- A **marketing brochure** is required as well, in **Bulgarian**.
- Test accounts are not required, because the application has no accounts.

The English report draft (`docs/report/report.md`, about 3,000 words, with an appendix) is the
technical source the agents and the maintainer have fact-checked.

## Decision

- **Two deliverables are written in Bulgarian and kept in the repository as source:**
  - the report: `docs/report/bg/report.md`, at most 5 A4 pages when built;
  - the brochure: `docs/brochure/` (HTML and CSS source, built to an A4 PDF).
- **The English report stays the technical source of truth.** `docs/report/report.md` and
  `docs/report/appendix.md` are fact-checked first (T-015). The Bulgarian report is a shorter
  text written from them. Every number in the Bulgarian text is copied from the English report.
  When a fact changes, the English text changes first, then the Bulgarian one, in the same PR.
- **PDFs are build outputs.** One script builds both PDFs with headless Chromium (Playwright is
  already a dependency of `web/`). PDFs are not committed; CI uploads them as artifacts and the
  final ones are attached to the release.
- **Slides** are the maintainer's (M-12). Their language is his choice; the outline in
  `docs/presentation/` stays in English as preparation material.
- **Everything else in ADR-0005 stands:** code, comments, commits, issues, PRs, ADRs, briefs,
  checkpoints and all other documentation are in English. UI text stays behind i18n keys.
- The maintainer, as the native speaker, approves the Bulgarian texts (M-10). Agents draft them.

## Consequences

- Two report texts must be kept in step until the submission. The rule "English first, same PR"
  and the T-015 fact pass limit the drift.
- The 5-page limit is checked by the build: the script fails if the report PDF has more than
  5 pages.
- The repository gains its first Bulgarian prose outside the UI locale files. The paths above are
  the only places for it.

## Alternatives considered

- **Translate at the last moment outside the repository.** No review history, and the text
  judges read would never pass the fact check.
- **Make the Bulgarian report the only report.** The agents' review, the fact pass and the
  links into the code are all in English; keeping the English source costs little.
