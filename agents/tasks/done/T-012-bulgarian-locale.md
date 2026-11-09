# T-012: Bulgarian locale and missing-key CI check

- **Status:** Done — PR #59 merged; main CI 42582259613 green
- **Owner:** agent:codex
- **Sprint:** 2
- **Depends on:** T-009 (WIL-27, Done)
- **Linear issue:** [WIL-37](https://linear.app/wildfirebg/issue/WIL-37)
- **Related ADRs:** ADR-0005
- **Branch:** `feat/T-012-bulgarian-locale`

## Goal

The whole interface is available in Bulgarian, and CI fails if a key exists in one language and not the other.

## Scope

**In scope** (verbatim from Linear)

* Add the `bg` locale for every string in `web/`, including error messages for every stable API error code and the legend.
* Language switcher that remembers the choice (`localStorage` in try/catch) and defaults to the browser language.
* A CI script that compares the key sets of `en` and `bg` and fails on any difference or empty value.

**Out of scope:** translating documentation.

## Acceptance criteria

Verbatim from Linear:

- [x] Every key exists in both languages. The CI check fails when one is removed (test it once).
- [x] No hard-coded user-visible English remains (search and report).
- [x] Text fits at 360 px width in both languages.
- [x] The Playwright suite (T-009) has one flow in Bulgarian.
- [x] Lint, typecheck, tests and build pass. CI is green.

## How to test

From `web/`: `npm run check:locales`, `npm run lint`, `npm run typecheck`,
`npm test -- --run`, `npm run build`, `npm run test:e2e`.
Temporarily remove a Bulgarian key and verify the locale check exits nonzero, then restore it.
Playwright uses the T-009 HTTP mock and GeoTIFF fixture, without an engine or GPU.

Evidence: `checkpoints/2026-11-09-codex-T-012-bulgarian-locale.md`;
implementation CI [42581540991](https://github.com/velislav088/WildfireBG/actions/runs/42581540991)
passed every enabled job. PR #59 merged and main CI 42582259613 passed; WIL-37 is Done.

## Notes for the agent

Wording for error messages should be plain, short Bulgarian; flag any term you are unsure of in the PR for the maintainer to check.
Preserve i18next and the API contract. Keep the map, selected point and result when switching languages.

## Done when

Definition of done (`agents/shared/definition-of-done.md`) holds, plus anything listed above.
