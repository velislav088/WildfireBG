# T-037: Show when a run was computed, on which device and in how long, plus a recent-runs list

- **Status:** Optional. Blocked (by T-059)
- **Owner:** agent:claude
- **Sprint:** 2
- **Depends on:** T-057, T-059 (same files). It comes after T-053
- **Linear issue:** WIL-69
- **Related ADRs:** ADR-0015
- **Branch:** `feat/T-037-run-time-device-history`

Written on 12 November 2026. **Optional.** For a few hours that day it was required: the
maintainer's "timestamp of the simulation" was read as the time a run was computed. He meant
how the fire grows over time, which is T-053. This task is optional again and starts only if
T-059 is merged by 27 November.

## Goal

Every result says when it was computed, on which device and how long it took. The GPU is the
point of the project, so the app shows it. A run opened later from its address shows when it was
computed, so nobody mistakes an old result for a new one.

## Scope

**In scope**

- The result summary in `web/src/`: "Computed on <date and time> on <device> in <time>".
- A list of the last five runs in this browser session.
- Locale files, unit tests, Playwright flows. Tokens from T-057 only.

**Out of scope**

- Any contract or API change. `finished_at`, `started_at` and `device` are already in the run
  status (`docs/api.md`).
- Server-side history.
- **Simulated time.** How far the fire is after N steps is the animation (T-053). A step has no
  calibrated duration (`docs/demo.md`, scenario 3), so the app never shows hours or minutes of
  fire time.

## Acceptance criteria

- [ ] A finished run shows its date and time from `finished_at`, in the browser's time zone and in the format of the interface language. The exact UTC value is in a `<time datetime>` element. A test fixes the time zone and checks English and Bulgarian.
- [ ] A run opened later from its address shows the time it was computed, not the time it was opened.
- [ ] The time taken is `finished_at` minus `started_at`. If either is missing, the browser-measured wall time is shown and labelled as such.
- [ ] CPU and CUDA runs show different device names. Verified once on the laptop with `WILDFIRE_ENGINE_DEVICE=cuda`; the run ids are in the checkpoint.
- [ ] A run without a `device` field shows no device text and no error.
- [ ] The list shows the last five runs of the session (time, landscape, wind, device, time taken). Choosing one redraws its overlay without a new run. Storage is in memory or `sessionStorage` inside try/catch; the page works when storage is blocked.
- [ ] English and Bulgarian text. Axe passes. Unit and Playwright tests. CI is green.

## How to test

```
cd web
npm run lint && npm run typecheck && npm test -- --run
npm run check:locales && npm run check:tokens
npm run build && npm run check:budget
npx playwright test
```

Then on the local stack: one run with `WILDFIRE_ENGINE_DEVICE=cpu` and one with `cuda`, and
compare the two summaries.

## Notes for the agent

- Use `Intl.DateTimeFormat` with the interface language. Do not add a date library.
- `web/src/api/mock.ts` already fills `created_at`, `started_at` and `finished_at`.
- The command menu (T-059) may get a "recent runs" group from this list. Add it only if it is
  small; otherwise propose it in the checkpoint.

## Done when

Definition of done holds and the criteria above are met.
