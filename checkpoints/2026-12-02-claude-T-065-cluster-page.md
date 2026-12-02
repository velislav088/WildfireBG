# Checkpoint: 2026-12-02, claude, T-065 cluster page

- **Agent:** claude
- **Session length:** about 3 hours (the whole day's session, of which this task is one part)
- **Sprint:** 1
- **Branch(es):** `feat/T-065-cluster-page`
- **PR(s):** to be filled in when opened

## Done this session

- T-065 (WIL-112): the page `/cluster`. It reads `GET /v1/workers` and `GET /v1/stats` every five seconds, pauses while the tab is hidden and asks at once when the tab returns. It shows three totals, one card per machine (state, device, simulations finished, median time, last heard from) and a bar per machine for the median time, with a "N times faster" line when both a processor and a graphics card have a median.
- Failure behaviour: a failed refresh keeps the last data and says so; with no data there is an error with a "Try now" button; no workers shows an explanation. A polite live-region note announces a machine changing state, and the first answer announces nothing.
- English and Bulgarian text in `src/i18n/locales/*/cluster.json`, loaded with the page. Own stylesheet `src/cluster/cluster.css`, checked by `npm run check:tokens` (the script now checks every page stylesheet). Linked from the home page and from the map's command menu.
- `Api` gained `workers()` and `stats()`; `MockApi` serves sample data from a module that loads on demand (`src/cluster/demoData.ts`).
- Other merges earlier today, in the same session: nine Dependabot PRs (#169-#177), #143 (cluster API) and #135 (smoke script and uptime watch). The first deploy on the homelab and the Funnel (WIL-39, WIL-105) are recorded on their issues.

## Decisions made or changed

- none (no ADR). One budget change, delegated under the maintainer's manager role: the first-screen JavaScript limit in `web/DESIGN.md` and `web/scripts/check-budget.mjs` goes from 120 to 122 KiB. The entry script now knows a third route, which took the map from 119.8 to 120.2 KiB. None of the cluster page's code, text or sample data loads on the home or map pages (a Playwright test checks that no `Cluster-*.js` chunk is requested there). The maintainer may reverse it.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none (reads the routes of ADR-0025 as merged in #143)
- `config/spread_model.yaml`: none

## Tests and checks

- `npx tsc --noEmit`, `npm run lint`, `npm run check:locales` (182 keys), `npm run check:tokens`: clean.
- `npx vitest run`: 146 passed (21 new: `cluster-format.test.ts`, `cluster.test.tsx`, route cases in `home.test.tsx`).
- `npx playwright test`: 86 passed, 12 of them new (`e2e/cluster.e2e.ts`): two workers, a worker going offline within seconds without a reload (fake clock), totals rising after a run, API down then recovered, empty list, phone 360 px in English and Bulgarian, light and dark, with axe and 44 px targets, navigation from the home page, the brand link and the command menu, and no cluster chunk on the home and map pages.
- `npm run check:budget`: map 120.2, home 72.6, cluster 72.2 KiB gzip, budget 122.
- Screenshots at 1280 px (English, light) and 360 px (Bulgarian, dark) looked at by hand.
- Two subagents wrote the unit tests and the end-to-end tests while the page was built. The end-to-end one found a real defect (axe `label-content-name-mismatch`: the brand link's accessible name did not contain its visible text), fixed here.

## Blockers and open questions

- The acceptance line "stopping one worker is visible within about a minute" is proved against the mock with a fake clock, not yet against the two real workers: the laptop GPU worker is offline (WIL-49) and the homelab GPU worker is not started (WIL-85).
- The page has not been looked at on the public Funnel address yet: that needs this PR deployed (`bash deploy/update.sh` on the homelab after a tag, or a rebuild of `web`).

## Proposals outside scope

- `docs/testing.md` is generated; run `python scripts/docs/testing_evidence.py` after any test change.

## Next three actions

1. [claude] [WIL-112 T-065] Codex review, merge under the rule, deploy to the homelab, look at `/cluster` on the Funnel address.
2. [claude] [WIL-69 T-037, WIL-67 T-035] the other web items due today.
3. [maintainer] [WIL-49, WIL-85] switch on the laptop and the homelab GPU worker so the page shows real machines.
