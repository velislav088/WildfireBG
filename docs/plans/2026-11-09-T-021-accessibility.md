# T-021 accessibility implementation plan (WIL-47)

1. Add browser regressions for keyboard ignition, native fields, zoom buttons, focus, announcements, numeric legend, 44 px targets and 360 px overflow in English and Bulgarian. Add `@axe-core/playwright` and scan initial, result and error states without rule exclusions.
2. Choose the map centre with Enter/Space; preserve Leaflet navigation and add translated visible instructions and a focus crosshair. Keep run status mounted before changes for live announcements.
3. Preserve the existing Viridis colour stops and zero transparency; add numeric quarter ticks. Increase native fields and Leaflet zoom targets to 44 px and strengthen focus visibility over map tiles.
4. Run all web checks and the full browser suite; inspect both mobile screenshots, compare dependency audit against baseline, record limitations, open the WIL-47 PR and await green CI.

The existing palette uses Viridis stops (purple, blue, teal, green, yellow), which are sequential in lightness. Numeric 0/25/50/75/100% ticks and the separate transparent zero swatch support reading independently of hue. No model, API contract or palette semantics change is required.

References: [Playwright accessibility checks](https://playwright.dev/docs/accessibility-testing), [Matplotlib colormap guidance](https://matplotlib.org/stable/users/explain/colors/colormaps.html). Automated checks do not replace an assistive-technology user assessment.
