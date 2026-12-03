# Checkpoint: 2026-12-02, claude, T-015 final facts and Appendix 1

- **Agent:** claude
- **Session length:** one session
- **Sprint:** 3
- **Branch(es):** `docs/T-015-facts-and-appendix1`
- **PR(s):** see the pull request for this branch

## Done this session

- WIL-50 (T-015), fact pass over the English report and appendix, the Bulgarian documentation, the
  brochure, the presentation files (outline, Q&A in both languages, number sheet, speaker script,
  real-versus-simplified, deck copy), `docs/demo.md` and the root README. Stale items fixed:
  - "no public deployment" and "the public address will be listed": now the live address
    `https://homelab.tail2580a5.ts.net` (Tailscale Funnel, no domain);
  - workers: three real workers (Homelab CPU, Homelab GTX 1660, Laptop RTX 5050), confirmed from the live
    `GET /v1/workers`; the cluster page, the home page, the wind compass with the Open-Meteo current wind,
    the result line and the five-run history are described;
  - test counts: the 29 November results (90 / 216 / 120 / 73) replaced by the definitions of
    `docs/testing.md` (76 engine, 155 API, 152 web, 58 browser, 27 deployment, 131 scripts), which the
    generator checks in CI; CI jobs six plus the GPU job; 25 decision records (was 15);
  - the Open-Meteo wording (it only fills the wind fields once; the model reads the field);
  - `docs/demo.md` had a duplicated wind table and a stale second "Scenario 3" saying the app has no
    duration control; merged, and a scenario for the cluster page and the current wind added;
  - report and appendix lost the "draft" banners and the list of open maintainer items; a stale
    "validation against Kresna (T-011)" future-work item now says the comparison is done and poor.
- WIL-119 (T-081): the headings of the Bulgarian documentation were compared with Appendix 1 of the
  regulations (read from the PDF the maintainer supplied): ТЕМА, АВТОРИ, РЪКОВОДИТЕЛ, РЕЗЮМЕ 4.1 Цели,
  4.2 Основни етапи, 4.3 Ниво на сложност на проекта, 4.4 Логическо и функционално описание на решението,
  4.5 Реализация, 4.6 Описание на приложението, 4.7 Заключение. They already matched; the text now covers
  what each heading asks for (technology justification in 4.5, how to start in 4.6, results, applications so
  far and development in 4.7). A third figure, a screenshot of the live `/cluster` page, was added. Built
  with Times New Roman and the maintainer's local contacts file: 5 pages, no open marker, fonts Times New
  Roman only; the `.docx` builds. About two lines are left on page 5.
- `docs/submission/readiness.md`: each scoring criterion against evidence and an honest gap column.
- Terminology: in the Bulgarian text a run is "симулация" (as in the interface); the 500 random fires inside
  it are "симулирани пожари".

## Decisions made or changed

- none (no ADR). `scripts/docs/deck_facts_allow.json` gained the number 120 (the demo notes stop the slider
  at step 120); it had only passed because 120 was a test count.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- `python scripts/docs/testing_evidence.py --check`: passes.
- `python scripts/docs/deck_facts.py`: passes (after the allowlist entry).
- `node scripts/docs/build_pdf.mjs report`: 5 pages, 0 open markers; `build_pdf.mjs brochure`: 2 pages;
  `python scripts/docs/build_docx.py`: builds. Relative links of the changed Markdown files checked.
- Not run: the Python unit tests of `scripts/docs/` (no pytest in the local environment).
- Model numbers (benchmarks, equivalence table, validation figures) were compared with
  `docs/model/benchmarks.md` and `docs/model/validation.md`; they match.

## Blockers and open questions

- Placeholders in the maintainer's untracked `docs/report/bg/contacts.local.json`: `author_phone`,
  `author_email`, `mentor_phone`, `mentor_email`. Nothing personal was added to the repository.
- The laptop worker showed as offline when Figure 3 was taken; retake if it should show all three running.
- The brochure QR code still points to the repository, and the preview PNGs in `docs/brochure/` are older
  than the last text change.
- The uptime workflow does nothing until the repository variable `PUBLIC_BASE_URL` is set.

## Proposals outside scope

- A QR code for the live site on the brochure; a short user guide for first-time visitors.

## Next three actions

1. [maintainer] Fill the four contact placeholders and build the folder copy of the documentation with Times New Roman.
2. [claude] [WIL-50 T-015] Re-check the text after the other documentation and security pull requests merge.
3. [maintainer] Two timed mock sessions of the defence (T-086).

## Notes for the next session

The PDF page count depends on the font: CI uses Liberation Serif (same metrics). Any addition to the
Bulgarian report needs an equal cut. `web/node_modules` was linked from another checkout only to build the
PDF and was removed again.
