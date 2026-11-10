# ADR-0005: English repository, internationalised UI

- **Status:** Accepted. The sentence on the language of the judges' documentation is replaced by ADR-0020.
- **Date:** 2026-11-08

## Context

The maintainer wants the development work in English, with the user interface
available in Bulgarian later. Retrofitting translation into a finished UI is expensive.

## Decision

- **Everything in the repository is English:** code, identifiers, comments, commit
  messages, issues, PRs, ADRs, docs, checkpoints and task briefs.
- **The web UI uses react-i18next.** English is the source language. Every user-facing
  string is a key in `web/src/i18n/locales/en/*.json`. A Bulgarian file goes in
  `bg/` later. No hard-coded visible text in components.
- **The API returns machine-readable error codes**, not sentences. The frontend
  maps codes to translated messages.
- **Dates, numbers and units** are formatted with `Intl` for the active locale. The
  engine and API use SI units (metres, metres per second, degrees) internally.
- **Map labels and the Bulgarian place names** come from the data, with a note on the
  source's language.

## Consequences

- Adding Bulgarian is a translation task, not a code change.
- A CI check fails when a key exists in `en` but not in other locales once `bg` lands
  (planned for Sprint 1).
- Documentation for judges is in English. The Bulgarian UI is a feature to show, not a
  translation of the report.

## Alternatives considered

- **Bulgarian UI strings inline now.** Faster for a first demo, but creates the rewrite
  the maintainer wants to avoid.
- **Bulgarian repository.** Narrows the contributor pool and the judge audience.
