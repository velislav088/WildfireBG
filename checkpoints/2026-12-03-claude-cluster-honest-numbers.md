# Checkpoint: 2026-12-03, claude, cluster honest numbers

- **Agent:** claude
- **Session length:** about 1.5 hours
- **Sprint:** 2
- **Branch(es):** `fix/T-094-cluster-honest-numbers`
- **PR(s):** see the PR opened from this branch

## Done this session

A juror review of `/cluster` found three problems. All three are fixed in the web page; the API is
unchanged.

- **P0, the CPU looked fastest.** `GET /v1/workers` gave the Homelab CPU a 20 ms median from one
  tiny run, against 611 ms (GTX 1660, 22 runs) and 1465 ms (RTX 5050, 15 runs). The API reports no
  run size (members or steps) per worker, and there is no public run list, so the web cannot pick
  like-for-like runs or normalise per member-step. The page no longer draws bars or a ratio from
  these medians. The comparison section explains why and lists each machine as "Not enough
  comparable simulations yet", then quotes the measured like-for-like speed-up of the home page
  (9.8 to 13.4 times on the RTX 5050, report section 4). `fastest()` is removed. The machine card
  label now says "Median time per simulation, any size".
- **P1, "Device not verified yet".** Cause: `Cluster.announce` (api/wildfirebg_api/cluster.py)
  sets `worker_registry.device` to NULL whenever a new process instance takes the name, so after
  every restart the device is null until that process finishes a run (`Queue.finish` fills it).
  This fits the Homelab CPU (restarted in the restart tests of PR #192, and it rarely gets a run
  because it claims 3 s after the graphics cards) and the GTX 1660 (stopped and started in the
  takeover tests); not checked on the homelab database. ADR-0025 says "Before a worker has a verified device, return
  null", per process instance, so keeping or back-filling the device is a semantic change of an
  accepted ADR, not a tiny safe fix. API left alone. The card now says "Shown once a finished
  simulation reports its device" (bg: "Ще се покаже, когато завършена симулация съобщи
  устройството си"); `Queue.finish` can accept a successful run without device metadata, so the
  text promises no more than that. The name "CPU" is not used to guess the device.
- **P1, 44 against 1 + 22 + 15 = 38.** `/v1/stats` counts every retained successful run;
  `/v1/workers` counts runs per public name captured on the run, and lists only machines seen in
  the last seven days. Six CPU runs (stats: cpu 7) carry no listed public name (legacy runs before
  ADR-0025 or a process without a registered name). The page keeps both numbers and adds one line
  under the totals: "By the machines below: 38. Not on their cards: 6 (for example from machines
  no longer listed or without a public name, or finished since the cards were refreshed)."
  The causes are only examples, because the two endpoints are cached separately (Codex review of
  #197) and a run finishing between them also makes a difference (`splitRuns` in
  `web/src/cluster/format.ts`, never negative; hidden when zero; unit test for 39 against 38).
  The card label is now "Finished under this name".
- Tests: unit tests for `splitRuns`, the measured speed-up matching `FACTS`, the juror case
  (no ranking, honest device text, the split in en and bg, no split when the sums agree). E2E: a
  juror-case test with axe. `web/e2e/mockApi.ts` gained `jurorCluster` (the exact live answers of
  3 December) and `mockCluster`.
- Screenshots before and after, desktop 1280 and phone 390, en and bg:
  `docs/demo/screenshots/T-094/`.
- Docs: `docs/demo.md` and `web/README.md` describe the new section; `docs/testing.md` regenerated.

## Decisions made or changed

- none (no ADR). The speed-up numbers are copied into `MEASURED_SPEEDUP` (format.ts), not imported
  from `src/home/content.ts`: a chunk shared by home and cluster adds its name to the entry script
  (map first screen 125.272 KiB instead of 125.253). A unit test keeps the two equal.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none. Proposed for an ADR (not made): see Proposals.
- `config/spread_model.yaml`: none

## Tests and checks

- `npx vitest run`: 21 files, 219 tests passed.
- `npx playwright test` on a private port (4311): 128 passed, 2 failed (the known `sheet.e2e.ts`
  cases that hardcode 4173). Cluster e2e including axe: 0 violations.
- `npm run lint`, `npm run typecheck`, `npm run check:locales` (415 keys), `npm run check:tokens`: pass.
- `npm run check:budget` (deployment build): map 125.253, home 73.501, cluster 73.564 KiB (126).
- `python scripts/docs/testing_evidence.py`: regenerated.

## Blockers and open questions

- A fair live CPU-against-GPU comparison needs API data the web does not have.

## Proposals outside scope

- **ADR for a comparable runtime (needed for a live comparison).** Additive field per item of
  `GET /v1/workers`, for example `standard_median_run_ms` (median `compute_runtime_ms` over the
  worker's successful runs with `ensemble_size = 500` and `max_steps = 400`, null without one) and
  `standard_runs` (their count). Alternative: `median_ms_per_member_step` (needs the completed
  step count in the stored summary). Changes `docs/api.md` and ADR-0025.
- **ADR for the last known device.** Either keep `worker_registry.device` when a new instance
  takes the same public name, or return the device of the worker's latest successful run when the
  registry holds null. Both change ADR-0025's "null until this process verified it".

## Next three actions

1. [maintainer] review the PR and decide on the two proposals above.
2. [claude] if the comparable-runtime ADR is accepted, bring back bars that use only that field.
3. [claude] retake `/cluster` screenshots on the live site after deploy.

## Notes for the next session

- Live answers on 3 December 2026, 19:12 UTC: stats cpu 7 runs / 710 members, GTX 1660 22 / 18800,
  RTX 5050 15 / 10800; workers CPU 1 run, device null.
