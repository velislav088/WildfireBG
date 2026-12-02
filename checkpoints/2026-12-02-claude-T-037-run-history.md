# Checkpoint: 2026-12-02, claude, T-037 run history

- **Agent:** claude
- **Session length:** about 2 hours
- **Sprint:** 1
- **Branch(es):** `feat/T-037-run-time-device-history`
- **PR(s):** see the pull request for this branch

## Done this session

- T-037 (WIL-69): under a result, a line "Computed on <date and time> on <worker, device> in <duration>" linked to `/cluster`, and a list of the last five runs of the session. Choosing a run redraws its overlay through the normal polling path, without a submission; a result on screen is replaced and Undo restores it.
- Time from `finished_at` in the browser's zone and the page language, with the UTC value in `<time datetime>`. Duration from `started_at` and `finished_at`, else the browser-measured wall time, labelled as such. No device text without `device`.
- New code in `web/src/history/` (store, component, stylesheet), text in `history.json` (en, bg), loaded with the first result. `App.tsx` gained a small, local change. `Run` in `api/types.ts` gained optional `device` and `worker` (they are already in `docs/api.md`).
- The map's first-screen JavaScript went from 120.2 to 121.1 KiB gzip (budget 122).

## Decisions made or changed

- none

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- See the pull request for the commands and numbers.

## Blockers and open questions

- The app has no address for a single run, so "opened later from its address" does not apply; a run opened from the list keeps the time the API reported for it.
- Only 0.9 KiB of the map budget is left; the compass lane (WIL-67) shares it.

## Proposals outside scope

- none

## Next three actions

1. [manager] [WIL-69 T-037] review and merge the PR.
2. [claude] [WIL-67] compass: check the map budget after both merges.
3. [manager] [WIL-69 T-037] move the Linear issue states after merging.

## Notes for the next session

The e2e tests rewrite `GET /v1/runs/{id}` inside the page (an init script around `fetch`) to give runs fixed times and devices, because `e2e/mockApi.ts` belongs to another lane.
