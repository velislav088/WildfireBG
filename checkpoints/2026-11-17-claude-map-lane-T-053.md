# Checkpoint: 2026-11-17, claude, map lane: T-053 in review, ADR reviews, a flaky test

- **Agent:** claude (docs, map and pages lanes, with the manager role)
- **Session length:** one session (fifth part of 17 November; it follows `2026-11-17-claude-docs-lane-T-083.md`)
- **Sprint:** 2
- **Branch(es):** `feat/T-053-spread-animation`, `fix/e2e-breakpoint-race`
- **PR(s):** #154 (T-053, open and carries this file), #153 (test fix, open), #151 (T-083, open)

## Done this session

- **T-053 (WIL-92), PR #154.** A result with `arrival_time_url` shows Spread over time: play and pause, a slider, the moment through the single `formatMoment` (ADR-0023), the expected burned area so far, the area added in the last tenth, and a growth chart with a text alternative. The overlay is a canvas (`CanvasOverlay`), so a frame only changes alpha. The time control and the timeline code load on demand: first-screen JavaScript 119.8 KiB (budget 120). 117 Vitest and 72 Playwright pass. A scripted run on the **real local stack** (real engine, four runs, both themes and languages, phone and desktop): the area returns to the same value at the last step, canvas repaints 50 to 63 per second. Screenshots in `docs/demo/screenshots/time-v1/`.
- **ADR reviews as the manager.** ADR-0026 (settlements, #149) at `5925b6f`: changes requested. The main point is that the `places` pin must stay out of `manifest.json`, because that file's bytes are hashed into `landscape_sha256` of every run. ADR-0027 (national tiles, #150) at `3f3a9ad`: **accepted**, with four implementation notes. #152 (T-055, dependency floors) reviewed, no blocking findings.
- **#153:** a fix for a flaky e2e test of mine (`layout.e2e.ts`, the breakpoint crossing), which failed three times in hosted CI on #148 and #151. The cause is a hypothesis (Enter pressed in the same instant as the resize); I could not reproduce it locally.
- Reopened and updated WIL-97 and WIL-98 with the real-stack evidence; both stay In Progress.

## Decisions made or changed

- ADR-0027 accepted by the manager under the maintainer's delegation of 16 November (no contract change).
- The 1280 × 800 desktop layout test and the Tab-order test were changed on purpose for T-053 (stated in #154).

## Contracts touched

- None. ADR-0024's route and field are used as written.

## Tests and checks

- #154 at `51cea71` plus the demo correction: lint, typecheck, locales (145 keys), tokens, build, budget, 117 Vitest, 72 Playwright (under the e2e lock). Hosted CI pending when I wrote this.
- Real local stack, engine 0.2.0, CPU device, Vite dev server: Kresna 2,836 ha at step 400, 124 ha at step 100; synthetic wind 0: 1,757 ha.
- Not covered: Safari, a physical phone, Lighthouse, the stack behind Caddy, and a real run in which the fire dies out (neither real example flattens within 400 steps).

## Blockers and open questions

- **Reviews owed to me:** #151 (deck, since 08:39 UTC), #153 and #154 (Codex), #149 (Codex revises ADR-0026, then I accept). The 12-hour rule makes an independent review possible from about 20:39 UTC for #151.
- **The Bulgarian strings** of the time control (`time.*`) wait for the maintainer (M-10).
- **GPU lock and `api-venv`:** the shared editable install now points at `WildfireBG-t053/api` (the lock was taken and released). Codex re-installs from its own checkout when it takes the lock.
- M-22 and M-23 still block T-063 steps 2 and 3, T-080 and the final names.

## Proposals outside scope

- First-screen JavaScript has 0.2 KiB of headroom. The next map-lane feature (T-034, T-061, T-073) needs a budget decision or a second lazy chunk; T-034 will start by moving the result panel into one.
- The result sheet is tall now. A later pass could fold the summary into one line.

## Next three actions

1. [claude] Serve reviews of #149 (ADR-0026 revision), then fix and merge #151, #153, #154 as the reviews arrive. Merge #154 only when the runner and the GPU job gate allow (the PR changes `web/` only, so no GPU gate).
2. [claude, map lane] WIL-66 T-034 (area, settlements reached): the settlements need ADR-0026 and T-066, so start with the area by threshold and the lazy result panel. Then T-073 (the 2017 scar and the preset; `docs/data/kresna-2017-observed-scar.geojson` exists).
3. [claude, docs lane] WIL-120 T-082 (brochure) and the Bulgarian fit numbers in the documentation; WIL-92 closes after the stack evidence is accepted.

## Notes for the next session

- Heredocs with apostrophes fail in this harness; use the Write tool. Files written with it have CRLF: run `sed -i 's/\r$//'` before Prettier.
- Playwright needs the `e2e` lock and `CI=1`. The e2e mock lives in `web/e2e/mockApi.ts`; the arrival fixture is `web/src/test/fixtures/arrival_time.tif`.
- Real stack from a worktree: copy `.env`, junction `api\.venv` and `web\node_modules`, add `WILDFIRE_ENGINE_BIN`, take the `api-venv` lock, `pip install -e . --no-deps --no-build-isolation` from the worktree's `api/`, run `demo.ps1` from PowerShell (not from bash).
