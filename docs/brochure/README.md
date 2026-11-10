# Brochure in Bulgarian (T-050, ADR-0020)

`brochure.html` is the marketing brochure: **one A4 sheet, two sides**, portrait. This is the default
format; the required format (size, page count, print or digital) is not confirmed from the regulations
(open question on M-01). If it differs, change the layout and keep the content.

- Side 1: name, one sentence that says what it does, a real result on the Kresna tile with its legend,
  three benefits.
- Side 2: how it works in four steps, who it is for, why it can be trusted (CPU and GPU agree, open
  source), the honest limit, where to try it, and the data attribution in small print.
- Look: the colours and the type of `web/DESIGN.md` (spruce for actions, ember only for the fire dot),
  IBM Plex Sans. The viridis strip in the legend is the data ramp of the app.

## Build

```
cd web && npm ci && npx playwright install chromium     # once
cd .. && node scripts/docs/build_pdf.mjs brochure        # writes dist-docs/brochure-bg.pdf
```

The script fails unless the PDF has exactly 2 pages. The PDF is not committed; CI builds it and uploads it
with the report as the artifact `competition-pdfs`. Images come from `../report/bg/figures/`.

## Open placeholders

Two `[TODO]` markers on side 2: the public address and its QR code (after T-014). The QR code must be
generated from the real address and checked with a phone; a wrong code on a printed brochure cannot be
fixed. Images should stay at 150 dpi or more at printed size: the map crop is 600 px wide and prints at
about 170 mm, which is **90 dpi**, so replace it with a larger screenshot of the deployed site before the
brochure is printed.

## Numbers and their sources

All from `docs/report/report.md`: 500 simulations (§2); up to 13.4× faster than one CPU thread, 15 of 15
runs identical (§4); a 512 × 512 grid of 30 m cells (§5); the Jaccard comparison is described, not
quoted (§6). Data attribution is `docs/data/ATTRIBUTION.md`, shortened and Bulgarian.
