# Language

The user switches the interface between English and Bulgarian with the language select in the
header. A finished result stays on the map, the choice is remembered, and every label,
number and error message follows the language.

## Sub-features

- `lang-switch` switches with the select `language.label` ("Language" / "Език").
- `lang-keep` keeps the map state and result after a switch.
- `lang-remember` keeps the choice after a reload.
- `lang-format` formats numbers and coordinates with the locale (decimal comma in `bg`).

## How to get to it (user POV)

- The select in the header of every page.
- The command menu on the map: "Language".
- The browser's language on the first visit.

## Driving it with Playwright

Preconditions:

- The baseline in `README.md` holds.
- Start the context with `locale: 'bg'` to test the first-visit default.

- **Run in Bulgarian.** Run `node .claude/skills/verify-wildfirebg/scripts/drive-run.mjs --locale bg`.
  The ignition line reads `Начална точка: 41,90946°, 24,61109°` (decimal comma), and the
  run reaches the `bg` text of `status.succeeded`.
- **Switch.** Call `getByLabel(bg.language.label).selectOption('en')`. The labels become
  English, and `.probability-image` and the legend stay visible with no new `POST /v1/runs`.
- **Remember.** Call `page.reload()`. The select still has the value `en`.

## Gotchas

- Labels must come from both locale files. A selector written in English fails in `bg`
  and proves nothing about the translation.
- The proven `bg` run on 15 Dec sent `wind: { speed_ms: 10, toward_deg: 45 }`. Check
  `run.json` to confirm that the form values, not the defaults, were sent.
