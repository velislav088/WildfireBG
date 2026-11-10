# T-048: Simulation length control in the web app

- **Status:** Done: PR #117 merged after #116; main CI run 42859425382 passed.
- **Owner:** agent:claude
- **Sprint:** 1
- **Depends on:** T-041
- **Linear issue:** WIL-86
- **Related ADRs:** none (no contract change)
- **Branch:** `feat/T-048-simulation-length-control`

## Goal

The user can choose how long the simulation runs, so demo scenario 3 ("how far does the fire get
in a shorter or longer time") works in the app and no longer needs a hand-written API call. The
maintainer approved a **gated** control on 10 November 2026: a fixed set of choices inside the
API limit, not a free number field.

## Scope

**In scope**

- `web/`: the control, its i18n keys (English and Bulgarian), the command menu entry, unit tests
  and Playwright flows.
- `docs/demo.md`: scenario 3 and the "Decisions for the maintainer" list.

**Out of scope**

- A time slider or animation (T-053).
- Any text that converts steps to hours or minutes.
- `api/`, `docs/api.md`: `max_steps` already exists, with a limit of 1000.

## Acceptance criteria

- [x] A "Simulation length" control with exactly three choices: Short (100 steps), Standard (400 steps, the default) and Long (1000 steps). The values live in one constant. No free input.
- [x] The label shows the number of steps. The app does not present a step as minutes or hours anywhere: `docs/model/spread-model.md` says a step has no calibrated duration.
- [x] Choosing Long shows a short translated note that the run takes longer.
- [x] The chosen value is sent as `max_steps`. A test asserts the request body for each choice. The default request is unchanged (400).
- [x] The control follows the T-021 rules: keyboard access, 44 px targets, WCAG AA contrast, no horizontal scroll at 360 px. It has an entry in the command menu.
- [x] Every string is an i18n key in English and Bulgarian. `npm run check:locales` passes.
- [x] `docs/demo.md` scenario 3 uses the control, and the "Decisions for the maintainer" entry about the duration control is removed.
- [x] Lint, typecheck, unit tests, Playwright and `npm run check:budget` pass. CI is green.

## How to test

```
cd web
npm run lint && npm run check:locales && npm run typecheck && npm test -- --run && npm run build
npm run check:budget
npm run test:e2e
```

Real stack: run the three lengths on Kresna with the ignition and wind of `docs/demo.md`
scenario 3 and compare the burned areas with its table (169 ha, 2,942 ha, 12,279 ha expected
burned area at 500 members; the app picks its own seed, so expect small differences).

## Notes for the agent

- Today `max_steps: 400` is a literal in `web/src/App.tsx`. Replace it with the selected value.
- "Gated" is the maintainer's word. It means a closed set of choices, so a visitor cannot ask the
  public service for an arbitrary value. Do not add a fourth choice or an "advanced" field.
- A step has no calibrated duration (`docs/model/spread-model.md`, "Step rule" and
  "Limitations"). Labels say "100 steps", never "100 minutes". The Bulgarian word for step in
  the locale files is the one to reuse.
- The 1000-step run takes about 50 s on the CPU worker and well under that on a GPU. The note
  for Long must not promise a time; say that it takes longer.
- T-053 will place a time control next to this one. Leave room in the layout; do not build it.

## Done when

Definition of done holds, the criteria above are met, and screenshots of the control (desktop
and 360 px, both languages) are attached to the PR.

Completion evidence: `checkpoints/2026-11-10-codex-T-048-review-handoff.md` and
`docs/demo/screenshots/T-048/README.md` (eight reviewed captures, both themes).
