# Simulation length control

Review captures for PR #117. Each shows Long selected and its translated longer-run note.
Desktop is 1280 × 800; mobile is 360 × 780 with a full-page capture. The existing HTTP mock
serves the landscape and transparent map tiles, so capture does not need the API or network.

| Language | Desktop light | Desktop dark | Mobile light | Mobile dark |
|---|---|---|---|---|
| English | [View](en-desktop-light.png) | [View](en-desktop-dark.png) | [View](en-mobile-light.png) | [View](en-mobile-dark.png) |
| Bulgarian | [View](bg-desktop-light.png) | [View](bg-desktop-dark.png) | [View](bg-mobile-light.png) | [View](bg-mobile-dark.png) |

Reproduce from `web/`:

```powershell
npx playwright test -c playwright.screens.config.ts length.screens.ts
```

The capture verifies the three choices, Standard default, Long note, contained option names,
and no horizontal page scroll before saving each image. Bulgarian Standard wraps inside its
card at both widths. No source strings or choice values were changed for the captures.
