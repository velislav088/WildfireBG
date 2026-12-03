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
with the report as the artifact `competition-pdfs`. The native map image comes from
`../report/bg/figures/`; `preview-side-1.png` and `preview-side-2.png` show the rendered PDF pages.

## Open placeholders

There are no open markers. Side 2 shows the repository address and its QR code (`qr-github.svg`, made
with the `segno` Python package from `https://github.com/velislav088/WildfireBG`) and, as text, the public
site `homelab.tail2580a5.ts.net` (no QR code for it yet). Scan the printed code with a phone before printing; a wrong code on a printed brochure cannot
be fixed. The full 600 × 520 px map prints at 100 × 86.7 mm, **152.4 dpi** in both directions,
without enlarging or cropping the source. Keep at least 150 dpi if it is replaced.

## Numbers and their sources

All from `docs/report/report.md`: 500 simulations (§2); 6 m/s wind and the 0–100% probability legend
(§3, Figure 2); up to 13.4× faster than one CPU thread on RTX 5050 Laptop GPU versus AMD Ryzen 7 260,
15 of 15 runs identical with zero difference (§4); a 512 × 512 grid of 30 m cells (§5); the Jaccard
comparison is described, not quoted (§6). The benchmark source and hardware are printed on side 2.
Data attribution follows `docs/data/ATTRIBUTION.md`, including its exact English adapted-DEM notice.
