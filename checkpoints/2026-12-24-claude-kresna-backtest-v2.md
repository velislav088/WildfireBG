# Checkpoint: 2026-12-24, claude, Kresna back-test v2 frozen, run and reported

- **Agent:** claude
- **PR(s):** #228, #230

## Done this session

- **WIL-173, #228.** The protocol of back-test v2 is on `main` in `adb8a38`: inputs with hashes, 15 runs,
  scores, two references, thresholds and rules. Seven Codex rounds.
- **WIL-174, #230.** The 15 runs, the CPU check and the scoring, then all of it again from a fresh clone with
  a second build. **Model 0.4 failed, on timing and on shape.**
- Inputs and runs are offered as the pre-release `backtest-v2-2026-12-24`.

## Decisions made or changed

- The maintainer approved the thresholds before the merge and did not change them after the result.
- The maintainer decided to go ahead although the scores of "no spread" had been computed, unseen, in tests
  of the scorer. The plan and the results page say so.

## Contracts touched

- None. `config/spread_model.yaml` has not changed.

## Tests and checks

- Primary run: 16 of 96 later detections (0.167, pass mark 0.50) and Jaccard 0.056 (pass mark 0.30).
  "No spread" scores 26 of 96 and 0.070.
- CPU and GPU equal in every cell. The repeat has identical counts and byte-identical rasters. No void set.
- Runs of 500 members and 28,800 steps: 4 to 34 s of engine time on the RTX 5050. The primary run on one CPU
  core: about 232 s.

## Blockers and open questions

- WIL-174 stays open until `/kresna` and the result notes quote the numbers. The sentences are in a comment
  on WIL-199.

## Proposals outside scope

- **The Kresna landscape of the public site uses the 2019 fuel map, made after the 2017 fire.** Between the 2016
  and 2019 maps the fuel class changed in 52 % of the cells inside the scar and in 0.3 % outside. A newer map suits a
  fire today and does not suit a replay of 2017. A sentence on `/kresna` would help.
- At the overpass 14 hours after time zero, the predicted area reached 0.95 km from the ignition cell and touched 4 of 35 footprints.
  44 of the 49 wind values are below the calibrated range, and removing the wind changed the scores little. Finer
  wind and the missing processes belong in an ADR, not in a refit to this fire.

## Next three actions

1. [claude] [WIL-199] Put the v2 numbers on `/kresna` and in the result notes, then close WIL-174.
2. [maintainer] [WIL-157] Decide whether the second fire is done. The brief is ready.
3. [claude] [WIL-175] Session 3: the wind-change editor.

## Notes for the next session

- The Kresna v2 runs took 4 to 34 s of engine time each on CUDA, in two calls. The CPU check took about 232 s.
- Do not edit `docs/model/backtest-v2-plan.md`. Corrections go into `validation.md` with a date.
- `backtest_v2.py` works only while the files in its `FROZEN` list equal the registration. When `sim/src` or
  `config/spread_model.yaml` changes on `main`, repeat v2 from a checkout of `adb8a38`.
- When memory runs low, Claude Code can stop background commands of an idle session. A stopped
  Codex review continues with `codex exec resume <session id>`.
