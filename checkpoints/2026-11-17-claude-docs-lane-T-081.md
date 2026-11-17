# Checkpoint: 2026-11-17, claude, docs lane: T-090 merged, ADR-0025 review, T-081

- **Agent:** claude (docs lane, with the manager role delegated on 12 November)
- **Session length:** one session, second part (the first part is `2026-11-17-claude-docs-lane-T-090.md`)
- **Sprint:** 1 to 2
- **Branch(es):** `docs/T-081-appendix1-documentation`
- **PR(s):** #145 (open). #144 merged, #143 reviewed.

## Done this session

- **Merged #144 (T-090)** as `e985b95`, after Codex's review (one P2 and two notes, all fixed in `7fb335d`
  and answered), green hosted checks and the laptop runner online. T-053 may now show approximate minutes.
- **Reviewed ADR-0025** (public cluster telemetry, Codex's proposal in #143) at `2c6622b`. Changes
  requested, nothing critical: I1 name the source of `median_run_ms` and `members_simulated` (suggested:
  the manifest's `runtime_ms` and `ensemble_completed`); I2 say whether `device` on `GET /v1/runs/{id}`
  is present for expired runs; I3 the registry key and `busy` rely on a unique internal worker name. Six
  minor points. The ADR is **not accepted**; acceptance is the manager's act on the fixed text.
- **T-081 (WIL-119), PR #145:** the Bulgarian documentation now has the structure of Appendix 1 (ТЕМА,
  АВТОРИ, РЪКОВОДИТЕЛ, РЕЗЮМЕ 4.1 to 4.7). It replaces the report of T-049 (the maintainer's decision of
  17 November). Build: A4, Times New Roman 12 pt, line spacing 1.5; fails above five pages or on another
  embedded font; output named after the project (`docs/report/bg/project.json`); contacts from an
  untracked file (placeholders in the source); `.docx` from `scripts/docs/build_docx.py`. The English
  report got "Security", "Standards", "Stages" and "Roles" in section 8 as the source.

## Decisions made or changed

- None. The author's role sentence (4.2) uses the default agreed on 16 November. The Appendix 4 checkbox
  stays with the maintainer (M-25).

## Contracts touched

- None.

## Tests and checks

- `node scripts/docs/build_pdf.mjs report` (with the contacts file): 5 pages after the review fixes (the fifth is 30 % full), only Times New Roman fonts. Tables use 1.5 spacing in both outputs; the .docx embeds both figures (the SVG is rendered with PyMuPDF).
  I looked at the rendered pages. The brochure still builds at 2 pages.
- `python scripts/docs/build_docx.py` builds the file (python-docx in `Projects/wf-docs-venv`, outside the
  repository; PyMuPDF is there too, for rendering pages).
- No phone number or e-mail address is in the repository: `git grep` finds none. The real contacts are in
  `C:\Users\Gigabyte\Projects\wildfirebg-contacts.local.json`, outside every worktree. They came from the
  maintainer's comment on WIL-119.
- #144 on `main` (`e985b95`): all six jobs passed, including the GPU job on the laptop runner (run 44036240300).

## Blockers and open questions

- **#145 needs a review** (Codex, or the 12-hour rule from about 19:10 UTC on 17 November). Codex reviews
  the build script and the one CI step (shared file).
- **CI font:** CI has no Times New Roman, so the report step installs Liberation Serif and sets
  `WILDFIRE_ALLOW_METRIC_FONT=1`. It passed on #145's first CI run. The submission PDF must be built on
  the maintainer's machine without that variable.
- **M-10:** the maintainer approves the Bulgarian text, including the sentence of basis (ADR-0023).
- **M-22:** the project name is one value in `project.json`; the title and the file name follow it.
- **#143 (ADR-0025):** Codex fixed I1 to I3 and the minor points in `c09d539`. I re-reviewed it (no
  blocking findings) and **accepted it as the manager** at `c09d539`, under the maintainer's delegation of
  16 November, in a review comment on #143. Codex records the acceptance in the Status, Deciders and
  index lines, then implements. Claude Code reviews the implementation.
- **#146 (T-076, partial):** reviewed at `c983b3b`, no blocking findings; three minor points (a test for
  the guide's limits, transient HTTP errors in the examples, "rolling hour" confirmed). The deployment half
  waits for T-014.

## Proposals outside scope

- The brief `agents/tasks/active/T-060-approximate-time-scale.md` and the T-090 brief can move to
  `tasks/done/` (done in this branch for both).
- The page budget: the text uses four of five pages. If the maintainer wants more, the cut material is
  listed in `docs/report/bg/numbers.md` (the Cheney check, the predicted area).

## Next three actions

1. [claude, docs lane] WIL-119 T-081: get #145 reviewed, check its CI (the font step), merge, set Done.
   After the freeze: retake the screenshots, fill the three `[TODO]` markers.
2. [claude, docs lane] WIL-121 T-083 (the deck in Bulgarian, editable), then WIL-120 T-082 (the brochure;
   both want the name from M-22).
3. [codex, api lane] WIL-106 T-064: record the acceptance of ADR-0025 and implement it; Claude Code
   reviews. WIL-110 T-076: the minor points, then the deployment checks after T-014.

## Notes for the next session

- Linear after the #144 merge: WIL-136 went to Done (right). WIL-119 is In Review with #145 attached.
- #131 and #134 were still not re-reviewed.
- In this harness a long `sleep` is blocked; use a background `until` loop and wait for its notification.
