# T-050: Marketing brochure in Bulgarian

- **Status:** Done (merged in #122 on 10 November 2026; the maintainer's approval of the text is M-10)
- **Owner:** agent:claude
- **Sprint:** 2
- **Depends on:** T-049, T-041
- **Linear issue:** WIL-88
- **Related ADRs:** ADR-0020
- **Branch:** `docs/T-050-marketing-brochure`

## Goal

The competition requires a marketing brochure in **Bulgarian** next to the report (confirmed by
the maintainer on 10 November 2026). It presents WildfireBG to someone who has never seen it:
what it does, who it is for, why it is credible, and where to try it.

## Scope

**In scope**

- `docs/brochure/`: HTML and CSS source, images, a short README.
- The `brochure` target of the build script from T-049.

**Out of scope**

- The report (T-049). Slides (M-12).
- New screenshots that need the deployed site before T-014 is live: use the existing ones in
  `docs/demo/screenshots/` and replace them later.

## Acceptance criteria

- [ ] Side 1: the name, one sentence that says what it does, a screenshot of a real result on the Kresna tile, and three short benefits in plain Bulgarian.
- [ ] Side 2: how it works in four steps (click, wind, thousands of simulations on a GPU, probability map), the measured speed-up with its source, who it is for, the honest limit ("образователна оценка, не официална прогноза" or the maintainer's wording), the public address and a QR code to it, the repository address and the licence.
- [ ] It uses the web app's design tokens and typeface (`web/DESIGN.md`), so the brochure and the app look like one product.
- [ ] Every number is copied from `docs/report/report.md` and listed with its source in the PR.
- [ ] One command builds `brochure-bg.pdf`: exactly 2 A4 pages, fonts embedded, images at print resolution (at least 150 dpi at printed size).
- [ ] The data attribution required by `docs/data/ATTRIBUTION.md` is present in small print.
- [ ] The PDF is not committed. CI uploads it as an artifact. Screenshots of both sides are attached to the PR for the maintainer's approval.

## How to test

```
node scripts/docs/build_pdf.mjs brochure      # writes dist-docs/brochure-bg.pdf, fails unless it has 2 pages
```

Print side 1 in black and white at 100 %: the headline and the screenshot must still read.

## Notes for the agent

- **Format.** One A4 sheet, two sides, portrait, is the default. The required format (size, page
  count, print or digital) is not confirmed from the regulations text; the question is on M-01.
  If the answer differs, change the layout and keep the content.
- **Voice.** A brochure sells, but this project's credibility is its honesty. Every claim must be
  true of the code on `main`: no "accurate forecast", no "used by fire services". The limit line
  is mandatory.
- **Numbers.** Use few: the speed-up from `docs/model/benchmarks.md` (as copied into the
  report), the ensemble size, the grid. Each with its source in the PR.
- **QR code.** Generate it at build time from the public address in a small data file, so a
  domain change needs one edit. Until T-014 is live, use a visible placeholder and say so in
  the PR.
- **Design.** Use the frontend-design skill. The app's identity after T-041 is a cartographer's
  field sheet: spruce for actions, ember only for fire. The brochure follows it.
- **Images.** Screenshots are PNG files already in the repository. Do not add large new binaries;
  if a new image is needed, keep it under 500 kB.
- The maintainer approves the Bulgarian wording and the look (M-10).

## Done when

Definition of done holds, the criteria above are met, and the maintainer has the two page
screenshots in the PR.
