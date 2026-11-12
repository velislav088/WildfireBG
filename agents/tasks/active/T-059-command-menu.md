# T-059: Reorganise the command menu (Ctrl+K)

- **Status:** Blocked (by T-053)
- **Owner:** agent:claude
- **Sprint:** 1
- **Depends on:** T-057, T-058, T-053 (same files; order on the web path from 12 November)
- **Linear issue:** WIL-99
- **Related ADRs:** ADR-0005
- **Branch:** `feat/T-059-command-menu`

Written on 12 November 2026 from the maintainer's review of the demo (M-07): "the Control K menu
is a little unorganised".

## Goal

The command menu is ordered by what the user is most likely to do next, and reads as a set of
named groups. Today it is one flat list in the order the code builds it (landscapes, wind,
length, run, language). Every row repeats its group name, Run is near the bottom, and commands
that cannot be used now are mixed in with the rest.

## Scope

**In scope**

- `web/src/ui/CommandMenu.tsx`, the command list in `web/src/App.tsx` (move it to its own
  module), the locale files, the menu's styles on the tokens from T-057.
- Unit tests and the Playwright keyboard flow.

**Out of scope**

- New features behind the commands. A search library that breaks the JavaScript budget.
- The menu's keyboard model, which stays as it is.

## The order

| Group | Commands |
|-------|----------|
| Actions | Run the simulation; play or pause the spread (T-053); clear the result; undo |
| Scenario | Landscape (current value); simulation length (current value); wind speed; wind direction |
| View | Theme (system, light, dark); overlay opacity; hide or show the panel |
| Go to | Home page; map; source code; report |
| Language | English; Bulgarian |

With an empty filter the first row is the most likely next action: Run when a run is possible,
otherwise the step that is missing (choose a landscape, choose an ignition point).

## Acceptance criteria

- [ ] Commands are in the groups above, in that order, with one heading per group. A row does not repeat its group name.
- [ ] With an empty filter, the first row is Run when a run is possible, and otherwise the missing step.
- [ ] A command that cannot run now is dimmed, sits at the end of its group and shows a short reason ("choose an ignition point first"). A command that makes no sense in the current state (undo with nothing to undo) is hidden.
- [ ] Landscape and simulation length are one row each that shows the current value ("Landscape: Kresna Gorge"). Choosing the row shows its options in the same menu; Backspace on an empty filter or Esc goes back one level.
- [ ] The filter matches the label, the group and listed synonyms in both languages: "start" finds Run, "dark" and "тема" find the theme, "kresna" and "кресна" find the landscape.
- [ ] Each row has an icon from one icon set (inline SVG, no icon font), and its shortcut where one exists.
- [ ] Keyboard behaviour is as before: the field keeps focus, arrow keys move the highlight, Enter runs, Esc and the browser's Back close. The combobox and listbox roles stay valid; axe passes with the menu open in both themes.
- [ ] Unit tests cover the order, the first row in each state, disabled reasons, hidden commands and synonyms. A Playwright test covers the keyboard flow and the two-level choice.
- [ ] The JavaScript budget holds. CI is green.

## How to test

```
cd web
npm run lint && npm run typecheck && npm test -- --run
npm run check:locales && npm run check:tokens
npm run build && npm run check:budget
npx playwright test
```

Then by hand: open the menu in each state (no landscape, no ignition, ready, running, result
shown), in both languages, with the keyboard only.

## Notes for the agent

- **Start by invoking the `frontend-design` skill**, before any code.
- **Models to look at:** Spotlight on macOS, and the command menus of Linear and Raycast. All
  three put the likely action first, group the rest, and show a value where a command is a
  choice.
- **Where it is today.** `App.tsx` builds `commands` as one array (about line 360) and
  `CommandMenu.tsx` prints the group name inside every row. The `Command` type has `group`,
  `label`, `keys`, `disabled` and `run`; it needs a reason, an icon, synonyms and optional
  children.
- **Synonyms live in the locale files**, not in code, so that Bulgarian has its own.
- **Do not add commands for features that do not exist.** If overlay opacity or hiding the panel
  has no handler to call, leave that command out and say so in the checkpoint.

## Done when

Definition of done holds, the criteria above are met, and the checkpoint says whether the
optional T-037 still fits before 27 November.
