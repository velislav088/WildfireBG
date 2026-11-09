# Bulgarian locale implementation plan

**Goal:** Implement WIL-37 exactly as recorded in the task brief.
**Spec:** `agents/tasks/active/T-012-bulgarian-locale.md` and its linked Linear issue.
**Architecture:** Extend the existing i18next resources. Select a supported stored language,
then the first supported browser preference, then English. Keep storage failures harmless.
Update Leaflet labels separately from map creation so a switch preserves the map state.
**Tech stack:** React, i18next, TypeScript, Node, Vitest, Playwright.

The user's implementation request fixes the approach and authorizes execution.
No new framework, dependency, API contract or documentation translation is required.

## Steps

- [x] Restore context, inspect existing work, create isolated branch and exact Linear brief.
- [x] Add failing language-selection tests; confirm the original 29 tests pass.
- [x] Add Bulgarian resources, guarded persistence, accessible switcher and stable map labels.
- [x] Validate recursive key parity and non-empty string values in CI; run removal and empty-value mutations.
- [x] Run success, error and 360 px browser flows in both locales; verify switching preserves results.
- [x] Search for hard-coded visible English, review diffs, run all web checks, document evidence.
- [x] Write checkpoint, push PR, check remote CI and update Linear to In Review.

## Review focus

- Blocked storage: app starts, switches and submits without storage.
- Regional browser language: bg-BG resolves to bg; unsupported choices fall back to en.
- Existing result: switching preserves marker, image, wind and opacity, with translated zoom labels.
- Long translated text: no overflow at 360 px, including result and footer.
- Missing, extra or empty translations: check fails rather than relying on i18next fallback.
