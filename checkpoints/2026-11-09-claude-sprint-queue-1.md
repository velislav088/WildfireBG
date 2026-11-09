# Checkpoint: 2026-11-09, claude, sprint queue session 1

## Waiting on the maintainer (top of the list)

1. **WIL-80 (M-19):** paste `gpu-check-sm75-result.md` from the homelab. Until then WIL-75
   stays In Review and the GTX 1660 row in `docs/model/benchmarks.md` is not written.
2. **WIL-74 (T-041), PR #79:** look at the before and after screenshots in
   `docs/demo/screenshots/redesign/` and approve or comment. **Your approval is the merge gate.**
   The PR has no review comments yet, so there was nothing to fix. All stretch work waits on it.
3. **WIL-22 (M-07):** a five-minute self-guided walkthrough is ready at the top of
   `docs/demo/README.md`. The issue is untouched and still yours.
4. **WIL-42 (M-09):** choose the Kresna 2017 perimeter source, or cut. WIL-44 tooling is merged;
   the data itself is the open question (see below).
5. **WIL-41 (M-08):** report length and format. The report is not formatted until this is answered.
6. **Duration control (scenario 3 in `docs/demo.md`):** the app fixes `max_steps` at 400.
   Scenario 3 runs through the API unless you approve a UI control before the 1 December freeze.

- **Agent:** claude
- **Session length:** one session
- **Sprint:** 1
- **Branch(es):** `docs/T-027-demo-walkthrough`, `docs/T-027-measured-scenarios`,
  `feat/T-011a-kresna-perimeter`, this checkpoint branch
- **PR(s):** #82, #84, #93, #94, #60, #61, #74 merged; this checkpoint PR

## Done this session

- **A2 / M-07 prep (#84, merged):** five-minute CPU walkthrough. The non-burnable test points
  (41.89841 N 24.61157 E synthetic, 41.84413 N 23.12577 E Kresna) were found from `fuel.tif`,
  each inside a 7 × 7 block of class 0. UI strings were checked against the English locale.
- **D11 / WIL-53 follow-up (#93, merged):** wind and duration results measured with engine 0.2.0,
  Kresna, 500 members, seed 42, CPU. Wind toward 225°: 2,942 ha, centroid toward 244°. Wind
  12 m/s toward 90°: 3,379 ha, centroid toward 81°. Steps 100, 400, 1000: 169, 2,942,
  12,279 ha. The method is in `docs/demo.md`.
- **D12 / WIL-44 part 1 (#94, merged):** `scripts/data/rasterize_perimeter.py` with a 5-case
  unit test (CTest `perimeter_rasterization`). WIL-44 stays In Progress: no perimeter file yet.
- **Old open PRs merged after scrubbing Linear ids from their bodies:** #60 (report split and
  appendix, required before the final review), #61 (early model-doc fix), #74 (previous
  checkpoint), #82 (earlier checkpoint). `main` green after every merge.

## Decisions made or changed

- WIL-44 has a Linear blockedBy link to M-09. The prompt says it does not depend on M-09. I did
  the data-free part (script and test) and left the data choice to M-09. **The prompt and Linear
  disagree here.** Remove the link if the prompt is right.
- The engine runs used `--device cpu`: the CUDA build reports "no CUDA device found" from the
  agent shell, although the laptop has the RTX 5050. The full GPU check (queue item 20) needs a
  shell that can see the GPU.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- `scripts/data/test_rasterize_perimeter.py`: 5 pass (rasterio 1.5.2). `check_spdx.sh` passes.
- CI on every merged PR green; GPU job skipped by design. `main` green after the last merge.
- PR #94's `pull_request` event did not fire at first; closing and reopening the PR triggered CI.
- PR #73 (T-029) had a failed Engine job (the HTTP 504 dependency-fetch flake from the previous
  checkpoint). I re-ran the failed job and did not merge; T-029 comes later in the queue.

## Linear updates for the maintainer

- Linear is connected. WIL-44 set In Progress. Comments added on WIL-53, WIL-22, WIL-44, WIL-40 and WIL-50.
- **The integration still closes issues linked to a PR in Linear, even with no id in the PR
  body.** Merging #60 set WIL-40 to Done and #61 moved WIL-50 to In Progress. I restored both
  (WIL-40 In Progress, WIL-50 Todo). To avoid this, remove the PR attachment in Linear before
  merging, or accept that the state needs restoring after the merge.

## Next three actions

1. [maintainer] WIL-74 screenshots, WIL-80 sm75 result, WIL-42 perimeter source.
2. [claude] After PR #79 merges: WIL-66 T-034, WIL-67 T-035, WIL-69 T-037, then WIL-68 T-036.
3. [claude] WIL-40 T-022: continue the draft (unformatted until M-08). Then WIL-44 data once
   M-09 picks a source, then WIL-45 / WIL-36.

## Notes for the next session

- Not started for budget: WIL-40 drafting, WIL-71, WIL-59 completion, WIL-52, the fresh-clone
  demo check (D11, second half).
- Engine build that runs here: `WildfireBG-claude/sim/build-cuda/wildfire-sim.exe` (0.2.0,
  commit 3313566). Built Kresna rasters: `WildfireBG-M07-demo/data/landscapes/kresna/`. No
  compiler is on the PATH of the agent shell.
- Main checkout `WildfireBG` is on `feat/T-019-engine-device` with old untracked work. Do not
  clean it. Worktree `WildfireBG-walk` holds this session's branches.
- The previous prompt's "repo wins for facts, prompt wins for process" rule was applied to the
  WIL-44 blockedBy link above.
