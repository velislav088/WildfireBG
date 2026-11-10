# T-018: Landscape bounds on the map (web half)

- **Status:** Done: API #107 and web #116 merged; main CI run 42859022010 passed.
- **Owner:** agent:claude
- **Sprint:** 1
- **Depends on:** T-041
- **Linear issue:** WIL-34
- **Related ADRs:** ADR-0014, ADR-0016
- **Branch:** `feat/T-018-landscape-bounds-web`

## Goal

Users can see where they may click. The API half is done: `GET /v1/landscapes` items and the run
result's `grid` carry a read-only `bounds: {south, west, north, east}` in WGS 84 degrees (merged
in #107, ADR-0016). This brief is the remaining web half of the Linear issue.

## Scope

**In scope**

- `web/src/api/types.ts` (the `bounds` field), `web/src/map/` (rectangle, view fit, overlay
  placement), the outside-click message with its i18n keys, unit tests and Playwright flows.
- `web/e2e/mockApi.ts` and `web/src/api/mock.ts`: add `bounds` to the mocked landscapes and
  results (shared file rule in `agents/README.md`).

**Out of scope**

- `api/`, `docs/api.md`. New landscapes. Any engine change.

## Acceptance criteria

The Linear issue's criteria, with the two API ones already met:

- [x] `docs/api.md` states the origin corner and the `bounds` field. The OpenAPI contract test passes against it. (#107)
- [x] `GET /v1/landscapes` and the run result return correct bounds for the synthetic landscape. A test computes the corners from the manifest. (#107)
- [x] The map shows the rectangle. Clicking outside it shows a translated message and does not send a request.
- [x] The overlay uses `bounds` instead of the assumed corner from T-007.
- [x] Tests and lint pass. CI is green.

## How to test

```
cd web
npm run lint && npm run check:locales && npm run typecheck && npm test -- --run && npm run build
npm run test:e2e
```

- Unit: the view fit and the overlay corners come from `bounds` when present, and from the
  computed box (`web/src/map/bounds.ts`) when the field is missing.
- Playwright: a click outside the rectangle shows the message and no `POST /v1/runs` is sent.
- Real stack: on Kresna the rectangle is south 41.729160, west 23.055179, north 41.870869,
  east 23.244562.

## Notes for the agent

- Keep the computed box as the fallback for a response without `bounds`.
- `bounds` is a display envelope. The projected grid may be rotated against latitude and
  longitude, so a click inside the rectangle can still be outside the grid; the API then answers
  `ignition_outside_landscape`, and the existing error message covers it. The new client-side
  check is only for clicks outside the rectangle.
- The rectangle is a quiet outline in the redesign's tokens (`web/DESIGN.md`), not a filled
  shape, and it must not block clicks on the map.
- Keep the T-021 rules. The outside-click message goes through the existing `aria-live` region.
- The PR completes the Linear issue. The integration set it to Done once already when the API
  half merged; this time Done is correct.

## Done when

Definition of done holds and all five criteria are checked.
