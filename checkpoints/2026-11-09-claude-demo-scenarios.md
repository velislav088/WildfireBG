# Checkpoint: 2026-11-09, claude, demo scenarios and queue status

- **Agent:** claude
- **Session length:** one short session
- **Sprint:** 1
- **Branch(es):** `docs/T-027-demo-scenarios` (merged), `docs/session-checkpoint-2026-11-09-claude`
- **PR(s):** #80 (merged, WIL-53), this checkpoint PR

## Done this session

- WIL-53 T-027: `docs/demo.md` with three scenarios (ignition, wind, duration), the one-command
  stack start with the Kresna tile, a pre-demo checklist and an offline table. PR #80 merged,
  CI on `main` green, issue set to Done.
- WIL-74 T-041 (PR #79): no review comments, no reviews. Nothing to fix. Not merged: it waits
  for the maintainer's approval of the screenshots in `docs/demo/screenshots/redesign/`.
- Linear was connected and used for all status changes.

## Decisions made or changed

- Treated the Linear "blocked by M-15" link on WIL-53 as the freeze gate, not a prerequisite,
  because the brief says to do the docs before 1 December. Flag if that was wrong.
- Wind and duration scenarios have inputs and expectations but no measured results. They are
  marked "to record at rehearsal" in `docs/demo.md`. No numbers were invented.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- PR #80: all checks green, GPU job skipped by design. `main` run for the merge commit: success.
- The demo scenarios were not re-run: no compiler on the PATH of this machine, so no engine build.

## Blockers and open questions

- [maintainer] WIL-80 / WIL-75: `gpu-check-sm75-result.md` was not pasted. Step skipped. WIL-75
  stays In Review. When pasted: add the GTX 1660 (sm_75) row to `docs/model/benchmarks.md`,
  report differences from the RTX 5050, stop if the max difference is above 0.01.
- [maintainer] WIL-74: approve the redesign screenshots, then PR #79 can merge.
- [maintainer] Duration control: the app fixes `max_steps` at 400. Scenario 3 is API-driven
  unless a code change is approved before the freeze.
- WIL-41 / M-08 (report length and format) is still unanswered. Do not format the report yet.
- WIL-42 / M-09 (Kresna validation go or no-go) is unanswered, due 26 November.

## Proposals outside scope

- None.

## Linear updates for the maintainer

- WIL-53 Done. WIL-74 still In Review. WIL-75 still In Review.

## Next three actions

1. [maintainer] WIL-74: review screenshots; WIL-80: paste the sm75 result.
2. [claude] After T-041 merges: WIL-66 T-034, WIL-67 T-035, WIL-69 T-037, WIL-68 T-036 in that
   order, one PR each. Cut anything unfinished on 27 November and say so in Linear.
3. [claude] WIL-40 T-022: continue the draft without formatting until M-08 is answered. Then
   WIL-44 T-011a (observed Kresna 2017 perimeter, does not need M-09).

## Notes for the next session

- Not started this session, for budget: WIL-40 (items 5), WIL-44 (item 6), WIL-59 and WIL-71 (item 7).
- Main checkout `WildfireBG` is on `feat/T-019-engine-device` with old untracked work. Do not
  clean it. Use worktrees from `origin/main`.
- Open worktrees with unmerged work: `WildfireBG-t041` (PR #79), `WildfireBG-t022` (PR #60),
  `WildfireBG-ckpt` (PR #74), `WildfireBG-t015` (PR #61), `WildfireBG-t029` (PR #73).
